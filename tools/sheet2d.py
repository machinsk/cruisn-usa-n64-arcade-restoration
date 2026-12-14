import sys,json,collections
from PIL import Image
d=open(sys.argv[1],'rb').read()
imgs=json.load(open('out/img2d.json'))
W=1500; x=y=rowh=0; pos=[]
im=Image.new('L',(W,3000),60)
for i,(o,w,h,f1,f2) in enumerate(imgs):
    if x+w>W: x=0; y+=rowh+2; rowh=0
    im.paste(Image.frombytes('L',(w,h),d[o+8:o+8+w*h]),(x,y)); pos.append((i,hex(o),w,h,hex(f2),x,y)); x+=w+2; rowh=max(rowh,h)
H=y+rowh+2
im=im.crop((0,0,W,H)); im.save('out/img2d_all.png'); print(H)
json.dump(pos,open('out/img2d_pos.json','w'))
c=collections.OrderedDict()
for i,(o,w,h,f1,f2) in enumerate(imgs): c.setdefault(f2,[]).append(i)
for k,v in c.items(): print(hex(k),len(v),v[0],v[-1])
