import sys,json
from PIL import Image
d=open(sys.argv[1],'rb').read(); lo=int(sys.argv[2],0); hi=int(sys.argv[3],0); out=sys.argv[4]
forcew=int(sys.argv[5]) if len(sys.argv)>5 else 0
A=json.load(open('out/table.json'))
E=sorted([e for e in A if lo<=e[4]<hi and e[1]==4],key=lambda e:e[4])
def bestw(b):
    best=None
    for w in range(8,129,4):
        if len(b)%w or len(b)//w<4: continue
        n=(len(b)//w-1)*w
        s=sum(abs(b[i]-b[i+w]) for i in range(0,n,2))/(n/2)
        if best is None or s<best[0]: best=(s,w)
    return best[1] if best else 32
im=Image.new('L',(1100,900),40); x=y=rowh=0
for e in E:
    b=d[e[4]:e[4]+e[2]-8]; w=forcew or bestw(b); h=len(b)//w
    print(f'{e[4]:06x} sz={e[2]} w={w} h={h} tail={d[e[4]+e[2]-8:e[4]+e[2]].hex()}')
    if x+w>1100: x=0; y+=rowh+2; rowh=0
    im.paste(Image.frombytes('L',(w,h),b[:w*h]),(x,y)); x+=w+2; rowh=max(rowh,h)
im.crop((0,0,1100,y+rowh+2)).resize((2200,(y+rowh+2)*2),Image.NEAREST).save(out)
