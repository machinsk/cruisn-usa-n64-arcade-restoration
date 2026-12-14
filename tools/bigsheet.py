import sys,json,collections
from PIL import Image
d=open(sys.argv[1],'rb').read()
E=[e for e in json.load(open('out/table.json')) if 0x85504<=e[0]<0x9656c]
print(len(E), collections.Counter(e[1] for e in E))
for t in (1,2,3,4):
    c=collections.Counter(e[2] for e in E if e[1]==t); print(t, c.most_common(10), 'span', hex(min(e[4] for e in E if e[1]==t)), hex(max(e[4] for e in E if e[1]==t)))
big=[e for e in E if e[1]==4 and e[2] in (2056,2024,2008)]
print('big', len(big))
# sheet: 64x32 tiles gray, 16 per row
W=int(sys.argv[2]); H=2048//W
per=1024//(W+1)
pages=(len(big)+per*24-1)//(per*24)
for pg in range(pages):
    im=Image.new('L',(per*(W+1),24*(H+1)),40)
    for i,e in enumerate(big[pg*per*24:(pg+1)*per*24]):
        t=Image.frombytes('L',(W,H),d[e[4]:e[4]+2048])
        im.paste(t,((i%per)*(W+1),(i//per)*(H+1)))
    im.save(f'out/big{W}_{pg}.png')
print(pages)
