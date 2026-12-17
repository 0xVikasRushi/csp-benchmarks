"""Reproduce rand_core 0.6 seed_from_u64 and rand 0.8 StdRng independently."""
import struct,hashlib,json
from Crypto.Hash import keccak
def message(size):
    mask=2**32-1
    seed=size
    key=[]
    def rot(x,n):return ((x<<n)|(x>>(32-n)))&mask
    for _ in range(8):
        seed=(seed*6364136223846793005+11634580027462260723)%(2**64)
        key.append(rot((((seed>>18)^seed)>>27)&mask,32-(seed>>59)))
    data=b''
    for i in range((size+63)//64):
        init=list(struct.unpack('<4I',b'expand 32-byte k'))+key+[i,0,0,0]
        v=init[:]
        for _ in range(6):
            for offset in (0,1):
                for j in range(4):
                    a,b,c,d=[4*k+(j+k*offset)%4 for k in range(4)]
                    for x,y in ((16,12),(8,7)):
                        v[a]=(v[a]+v[b])&mask
                        v[d]=rot(v[d]^v[a],x)
                        v[c]=(v[c]+v[d])&mask
                        v[b]=rot(v[b]^v[c],y)
        data+=struct.pack('<16I',*((x+y)&mask for x,y in zip(init,v)))
    return data[:size]
def digest(b):return keccak.new(digest_bits=256,data=b).hexdigest()
assert digest(b'')=='c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470'
if __name__=='__main__':
 print(json.dumps({n:dict(sha256=hashlib.sha256(message(n)).hexdigest(),keccak=digest(message(n)),blocks=n//136+1) for n in [2048,128,512,256]},indent=2))
