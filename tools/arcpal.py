# Arcade texture/palette helpers. Texture RAM: 8-bit texels, 256-wide; palette RAM: 32768 x 15-bit RGB (in 32-bit LE words).
import struct, sys
from PIL import Image
def load(prefix):
    tex=open(prefix+'_textureram.bin','rb').read()[:0x400000]
    pr=open(prefix+'_paletteram.bin','rb').read()
    pal=[]
    for i in range(0,len(pr),4):
        v=struct.unpack('<I',pr[i:i+4])[0]&0x7fff
        pal.append(((v>>10&31)*255//31,(v>>5&31)*255//31,(v&31)*255//31))
    return tex,pal
def region(tex,x,y,w,h):   # y is the absolute row in the 256-wide strip
    return [tex[(y+r)*256+x:(y+r)*256+x+w] for r in range(h)]
def score(rows,pal,base):
    s=n=0
    for row in rows:
        for a,b in zip(row,row[1:]):
            if a and b:
                ca=pal[(base+a)&0x7fff]; cb=pal[(base+b)&0x7fff]
                s+=abs(ca[0]-cb[0])+abs(ca[1]-cb[1])+abs(ca[2]-cb[2]); n+=1
    return s/max(n,1)
def spread(rows,pal,base):
    # mean colour distance between far-apart pixels: a real palette shows contrast, a flat one does not
    px=[p for row in rows for p in row if p][::7]
    if len(px)<20: return 0
    h=len(px)//2; s=0
    for a,b in zip(px[:h],px[h:]):
        ca=pal[(base+a)&0x7fff]; cb=pal[(base+b)&0x7fff]
        s+=abs(ca[0]-cb[0])+abs(ca[1]-cb[1])+abs(ca[2]-cb[2])
    return s/h
def best(rows,pal,step=256,top=4):
    out=[]
    for b in range(0,32768,step):
        sp=spread(rows,pal,b)
        if sp<30: continue
        out.append((score(rows,pal,b)/sp,b))
    return sorted(out)[:top]
def render(rows,pal,base):
    h=len(rows); w=len(rows[0]); im=Image.new('RGB',(w,h))
    im.putdata([pal[(base+p)&0x7fff] if p else (70,70,90) for row in rows for p in row]); return im
if __name__=='__main__':
    tex,pal=load(sys.argv[1]); x,y,w,h=[int(v,0) for v in sys.argv[2:6]]
    rows=region(tex,x,y,w,h); b=best(rows,pal); print([(round(s,1),hex(k)) for s,k in b])
    render(rows,pal,b[0][1]).save(sys.argv[6])
