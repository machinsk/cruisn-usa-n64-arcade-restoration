# Interleave the Midway V-Unit main ROMs (4 byte-wide chips per 32-bit word, u10 = least significant byte).
import os,math,collections,re
D='roms/arcade'
groups=[['cusa-l41.u10','cusa-l41.u11','cusa-l41.u12','cusa-l41.u13']]+[[f'cusa.u{n+k}' for k in range(4)] for n in (14,18,22,26)]
out=bytearray()
for g in groups:
    chips=[open(os.path.join(D,f),'rb').read() for f in g]
    n=len(chips[0]); b=bytearray(n*4)
    for k,c in enumerate(chips): b[k::4]=c      # little-endian word order: byte0 = u10
    out+=b
open('out/arcade_main.bin','wb').write(out); print('main',len(out))
snd=b''.join(open(os.path.join(D,f'cusa.u{n}'),'rb').read() for n in range(2,10) if os.path.exists(os.path.join(D,f'cusa.u{n}')))
open('out/arcade_sound.bin','wb').write(snd); print('sound',len(snd))
def ent(b):
    c=collections.Counter(b); n=len(b); return -sum(v/n*math.log2(v/n) for v in c.values())
line=[]
for o in range(0,len(out),0x40000):
    b=out[o:o+0x40000]; line.append(f'{o:07x}:{ent(b):.1f}{"*" if b.count(0xff)>0.95*len(b) or b.count(0)>0.95*len(b) else ""}')
print(' '.join(line))
