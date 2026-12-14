# Reverse index: which non-texture asset entries mention a given set of asset ids (as aligned u16).
import sys,struct,collections; sys.path.insert(0,'tools')
from assets import *
def xref(r,ids,types=(0,1,2)):
    ids=set(ids); out=collections.defaultdict(list)
    for i,(ty,f,sz,o) in enumerate(r.E):
        if ty not in types or f or sz>0x10000 or o+sz>len(r.d): continue
        b=r.d[o:o+sz]
        for k in range(0,sz-1,2):
            v=struct.unpack_from('>H',b,k)[0]
            if v in ids: out[i].append((k,v))
    return out
if __name__=='__main__':
    r=Rom(sys.argv[1]); lo=int(sys.argv[2],0); hi=int(sys.argv[3],0)
    for i,h in sorted(xref(r,range(lo,hi+1)).items()):
        print(hex(i),'type',r.E[i][0],'size',r.E[i][2],[(k,hex(v)) for k,v in h][:6])
