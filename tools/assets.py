# Cruis'n USA N64 asset file: starts at ROM 0x80590. Table at +4: 0x30ed 8-byte entries
# (type<<28 | flags<<24 | size, pages<<24 | offset), offset relative to 0x80590. Asset id = table index.
# type 4 = texture: [w/4][h][u16][u16][u16 palette asset id] + w*h CI8.  type 3 = palette: 8-byte header + RGBA5551 words.
import struct
B=0x80590; T=B+4; N=0x30ed
class Rom:
    def __init__(s,path):
        s.d=open(path,'rb').read(); s.E=[]
        for i in range(N):
            a,p=struct.unpack('>II',s.d[T+8*i:T+8*i+8]); s.E.append((a>>28,(a>>24)&15,a&0xffffff,B+(p&0xffffff)))
    def tex(s,i):
        t,f,sz,o=s.E[i]; d=s.d
        if t!=4 or d[o]*4*d[o+1]+8!=sz: return None
        return dict(id=i,off=o,w=d[o]*4,h=d[o+1],f1=struct.unpack('>H',d[o+2:o+4])[0],f2=struct.unpack('>H',d[o+4:o+6])[0],pal=struct.unpack('>H',d[o+6:o+8])[0],px=d[o+8:o+sz])
    def pal(s,i):
        t,f,sz,o=s.E[i]
        if t!=3: return None
        out=[]
        for k in range((sz-8)//2):
            v=struct.unpack('>H',s.d[o+8+2*k:o+10+2*k])[0]
            out.append(((v>>11&31)*255//31,(v>>6&31)*255//31,(v>>1&31)*255//31,255 if v&1 else 0))
        return out
    def image(s,i,bg=None):
        from PIL import Image
        t=s.tex(i)
        if not t: return None
        p=s.pal(t['pal'])
        if not p: return Image.frombytes('L',(t['w'],t['h']),t['px']).convert('RGBA')
        p=p+[(255,0,255,255)]*(256-len(p))
        im=Image.new('RGBA',(t['w'],t['h']))
        im.putdata([p[b] for b in t['px']])
        return im
if __name__=='__main__':
    import sys,collections
    from PIL import Image
    r=Rom(sys.argv[1]); lo=int(sys.argv[2],0); hi=int(sys.argv[3],0); out=sys.argv[4]; scale=int(sys.argv[5]) if len(sys.argv)>5 else 1
    W=1500; x=y=rowh=0; sheet=Image.new('RGBA',(W,6000),(70,70,90,255)); n=0; nop=0
    for i in range(lo,hi):
        im=r.image(i)
        if im is None: continue
        if r.pal(r.tex(i)['pal']) is None: nop+=1
        if x+im.width>W: x=0; y+=rowh+2; rowh=0
        if y+im.height>6000: break
        sheet.alpha_composite(im,(x,y)); x+=im.width+2; rowh=max(rowh,im.height); n+=1
    sheet=sheet.crop((0,0,W,y+rowh+2))
    if scale>1: sheet=sheet.resize((sheet.width*scale,sheet.height*scale),Image.NEAREST)
    sheet.save(out); print(n,'textures',nop,'without palette',sheet.size)
