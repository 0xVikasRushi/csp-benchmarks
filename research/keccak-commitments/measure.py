"""Run from the output directory after the three builds. One process per proof."""
from pathlib import Path
import os,sys,json,subprocess,tempfile
from vectors import digest,message
out=Path('raw')
out.mkdir(exist_ok=True)
executables={'zk':'driver/target/release/spartan_counts','plain':'driver/target/release/spartan_counts','hyper':'hyper-build/target/release/hyperplonk','whirl':'whirl-driver/target/release/whirl-audit'}
def sample(system,n,phase):
    tag=out/f'{system}-{n}-{phase}'
    print(tag,flush=True)
    expected=digest(message(n))
    env=dict(os.environ,RAYON_NUM_THREADS='4',INPUT_SIZE=str(n),MODE=system,DIGEST_HEX=expected,EXPECTED_DIGEST=expected)
    for k in ('CAPTURE_PROOF','SPARTAN_TRACE','WHIRL_AUDIT','PROFILE_CALLS'):
        env.pop(k,None)
    if phase=='profile':env.update(CAPTURE_PROOF=str(tag)+'.bin',SPARTAN_TRACE='1',WHIRL_AUDIT='1',PROFILE_CALLS='1')
    with tempfile.NamedTemporaryFile() as ref,open(str(tag)+'.jsonl','w') as stdout,open(str(tag)+'.log','w') as stderr:
        ref.write(message(n));ref.flush()
        env['REFERENCE_FILE']=ref.name
        cmd=[executables[system]]+([str(n)] if system=='whirl' else [])
        p=subprocess.Popen(cmd,env=env,stdout=stdout,stderr=stderr)
        _,code,usage=os.wait4(p.pid,0)
        p.returncode=os.waitstatus_to_exitcode(code)
        if p.returncode:raise RuntimeError((tag,p.returncode))
    records=[json.loads(x) for x in Path(str(tag)+'.jsonl').read_text().splitlines() if x.startswith('{')]
    r=records[-1]
    if system in ('plain','zk'):
        assert r['wrong_digest_rejected'] and r['event']=='verified'
    else:assert r['verified'] and r['digest']==expected
    # ru_maxrss is bytes on macOS and KiB on Linux.
    if phase=='memory':Path(str(tag)+'.rss').write_text(str(usage.ru_maxrss//(1024 if sys.platform=='darwin' else 1))+'\n')
if __name__=='__main__':
 for n in map(int,os.getenv('SIZES','2048').split()):
    for s in executables:
        for phase in ('profile','memory','t1','t2','t3'):
            sample(s,n,phase)
