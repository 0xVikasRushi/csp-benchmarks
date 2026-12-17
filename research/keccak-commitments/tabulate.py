"""Run from the output directory after measure.py. Checks every count against the raw traces, then writes the CSVs."""
import csv,sys,statistics as st
from pathlib import Path
base=Path(__file__).resolve().parent
raw=base/'raw'
sys.path[:0]=[str(base/d) for d in ('spartan-results','hyper-results','whirl-results')]
from check_spartan import estimate,from_r1cs,read
from vectors import digest,message
from count import derive as hyper_model
from counts import derive as whirl_model
baseline={r['system']:r for r in csv.DictReader(open(base/'baseline.csv'))}
rows=[]; calls=[]
def write(name,data):
    with open(name,'w') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]))
        w.writeheader();w.writerows(data)
for n in sorted({int(p.name.split("-")[1]) for p in raw.glob("zk-*-profile.jsonl")}, reverse=True):
    for s in ['zk','plain','hyper','whirl']:
        tag=f'{s}-{n}-'
        def file(phase,ext='jsonl'):return raw/(tag+phase+'.'+ext)
        trace=read(file('profile'))
        p=trace[-1]
        timed=[read(path)[-1] for path in sorted(raw.glob(tag+'t*.jsonl'))]
        checked=timed+[read(file('memory'))[-1],p]
        b=n//136+1
        if s in ('zk','plain'):
            for x in checked:
                assert x['event']=='verified' and x['wrong_digest_rejected'] and x['C']==p['C'] and x['vars']==p['vars'] and x['size']==n
            # The compiled circuit's own header, read independently of the prover.
            assert from_r1cs(next((base/'driver/target/circuits').glob(f'keccak_{n}-*/keccak_{n}.r1cs')))==(p['C'],p['vars'],n)
            a=estimate(p['C'],p['vars'],s)
            c,m,r,h,w,wp=p['C'],a['M'],p['C'],a['padded_C'],p['vars']+33,2*a['padded_vars']
            shapes=a['shapes']
            assert len(trace)==1+len(shapes)
            for e in trace[:-1]:assert shapes[e['event']][:2]==(e['width'],e['length'])
            packed=m
            native='proof_bytes'
            degree=2
        else:
            for x in checked:assert x['verified'] and x['digest']==digest(message(n)) and p['M']==x['M']
            r=24*b;h=1<<(r-1).bit_length()
            wp=8192
            hyper,whirl=hyper_model(n),whirl_model(n)
            if s=='hyper':
                c=hyper['C'];w=5324;native='proof_native_bytes'
                assert p['wrong_digest_rejected'] and p['height']==h
                assert (p['meta']['width'],p['meta']['constraint_count'])==(w,hyper['templates'])
                assert f'base_elements={p["M"]}' in file('profile','log').read_text()
                degree=p['meta']['zero_check_mv_degree']
            else:
                c=whirl['C'];w=whirl['columns'];native='proof_bincode_bytes'
                assert p["wrong_digest_rejected"] and p["padded_rows"]==h and p['columns']==w
                assert p['templates']==whirl['templates']
                assert f'commit,packed_witness,{w},{h},{p["M"]},' in file('profile','log').read_text()
                # Whirlaway adds 29 selector checks per row and lacks 512 capacity checks plus the last-row check.
                assert c==hyper['C']+29*r-513
                degree=p['degree']
            m=(w if s=='hyper' else wp)*h
            assert p['M']==m
            packed=wp*h
            shapes={'trace' if s=='hyper' else 'packed_witness':(1,m,1)}
        for role,(width,length,e) in shapes.items():
            calls.append(dict(system=s,input_bytes=n,group=role,polys=width,length=length,extension_degree=e,base_elements=width*length*e))
        assert sum(x['base_elements'] for x in calls if x['system']==s and x['input_bytes']==n)==m
        def ms(k):
            return round(st.median(x[k+'_us']/1000 if s=='hyper' else x[k+'_ns']/1e6 for x in timed),3)
        row=dict(system=s,input_bytes=n,permutations=b,native_rows=r,padded_rows=h,columns=w,padded_columns=wp,degree=degree,C=c,M=m,packed=packed,C_over_M=round(c/m,5),C_over_packed=round(c/packed,5),packed_per_perm=packed/b,proof_bytes_median=st.median(x[native] for x in timed),prove_ms=ms('prove'),verify_ms=ms('verify'),samples=len(timed),maxrss_KiB=int(file('memory','rss').read_text()))
        rows.append(row)
        if n==2048:
            ref=baseline[s]
            assert (c,m,packed)==tuple(int(ref[k]) for k in ('C','M','packed_base_equiv')),(s,c,m,packed)
            print(f"{s:5} C, M, packed match baseline.csv | prove {row['prove_ms']:.0f} ms (baseline {float(ref['prove_ms']):.0f}) | "
                  f"peak {row['maxrss_KiB']>>10} MiB ({int(ref['peak_KiB'])>>10}) | proof {row['proof_bytes_median']:.0f} B ({ref['median_native_bytes']})")
write('results.csv',rows)
write('commitments.csv',calls)
