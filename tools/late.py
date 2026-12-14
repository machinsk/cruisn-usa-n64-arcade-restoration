import sys,json,collections
from PIL import Image
d=open(sys.argv[1],'rb').read()
A=json.load(open('out/table.json'))
E=[e for e in A if e[0]>=0x9656c]
print(len(E), collections.Counter(e[1] for e in E))
for t in (1,2,3,4):
    s=[e for e in E if e[1]==t]
    if s: print(t, collections.Counter(e[2] for e in s).most_common(8), hex(min(e[4] for e in s)), hex(max(e[4]+e[2] for e in s)), sum(e[2] for e in s))
def bestw(b):
    best=None
    for w in (8,16,24,32,40,48,56,64,72,80,96,112,128,160):
        if len(b)//w<4: continue
        n=(len(b)//w-1)*w
        s=sum(abs(b[i]-b[i+w]) for i in range(0,n,3))/(n/3)
        if best is None or s<best[0]: best=(s,w)
    return best[1]
tex=[e for e in E if e[1]==4 and e[2]>=512]
print('tex',len(tex))
x=y=0; rowh=0
im=Image.new('L',(1200,1500),40)
for e in tex:
    b=d[e[4]:e[4]+e[2]-8]; w=bestw(b); h=len(b)//w
    if x+w>1200: x=0; y+=rowh+1; rowh=0
    if y+h>1500: break
    im.paste(Image.frombytes('L',(w,h),b[:w*h]),(x,y)); x+=w+1; rowh=max(rowh,h)
im.crop((0,0,1200,min(1500,y+rowh+1))).save('out/late.png'); print(y+rowh)
