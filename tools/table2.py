import sys, struct, collections, json
d=open(sys.argv[1],'rb').read()
ents=[]
# scan aligned words for (size,ptr) pairs
o=0x1000
runs=[]; cur=[]
while o<0x100000:
    s,p=struct.unpack('>II',d[o:o+8])
    t=s>>28; sz=s&0xffffff; pg=p>>24; off=p&0xffffff
    ok = t in (1,2,3,4,5,6,7) and (s>>24)&0xf==0 and 0<sz<0x10000 and 0<pg<0x40 and 0x90000<off<0x750000 and pg==(sz+255)//256 + (0 if sz%256 else 0) or False
    if not ok:
        ok = t in (1,2,3,4,5,6,7) and (s>>24)&0xf==0 and 0<sz<0x10000 and 0x90000<off<0x750000 and abs(pg-(sz//256+1))<=1
    if ok:
        cur.append((o,t,sz,pg,off)); o+=8
    else:
        if len(cur)>=8: runs.append(cur)
        cur=[]; o+=4
print('runs',len(runs), 'entries', sum(len(r) for r in runs))
allents=[e for r in runs for e in r]
print('table span',hex(runs[0][0][0]),hex(runs[-1][-1][0]))
for r in runs[:6]+runs[-3:]: print(hex(r[0][0]),len(r))
print('types',collections.Counter(e[1] for e in allents))
print('offset span',hex(min(e[4] for e in allents)),hex(max(e[4]+e[2] for e in allents)))
print('sizes',collections.Counter(e[2] for e in allents).most_common(25))
json.dump(allents,open('out/table.json','w'))
