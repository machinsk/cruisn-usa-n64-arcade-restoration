# Render a ROM range as a contact sheet of vertical strips to eyeball textures.
import sys
from PIL import Image
rom, start, length, width, fmt, out = sys.argv[1], int(sys.argv[2],0), int(sys.argv[3],0), int(sys.argv[4]), sys.argv[5], sys.argv[6]
H = int(sys.argv[7]) if len(sys.argv)>7 else 1024
d = open(rom,'rb').read()[start:start+length]
if fmt=='rgba16':
    px=[]
    for i in range(0,len(d)-1,2):
        v=(d[i]<<8)|d[i+1]
        px.append((((v>>11)&31)*8, ((v>>6)&31)*8, ((v>>1)&31)*8))
elif fmt=='i8':
    px=[(b,b,b) for b in d]
elif fmt=='i4':
    px=[]
    for b in d:
        px.append(((b>>4)*17,)*3); px.append(((b&15)*17,)*3)
rows=(len(px)+width-1)//width
cols=(rows+H-1)//H
im=Image.new('RGB',(cols*(width+2),H),(255,0,255))
for i,p in enumerate(px):
    r=i//width; x=i%width
    im.putpixel(((r//H)*(width+2)+x, r%H), p)
im.save(out)
print(out, im.size)
