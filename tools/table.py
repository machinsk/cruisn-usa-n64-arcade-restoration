import sys, struct, collections
d=open(sys.argv[1],'rb').read()
# entries are (w_size, w_ptr) pairs; find extent by walking back/forward from 0x90004 while chain property holds
def ent(o):
    s,p=struct.unpack('>II',d[o:o+8]); return s,p
o=0x90004
# walk back
while True:
    s,p=ent(o-8); s2,p2=ent(o)
    if (p&0xffffff)+(s&0xffffff)==(p2&0xffffff): o-=8
    else: break
start=o
o=0x90004; n=0
while True:
    s,p=ent(o); s2,p2=ent(o+8)
    if (p&0xffffff)+(s&0xffffff)==(p2&0xffffff): o+=8
    else: break
end=o+8
print('chain',hex(start),hex(end),(end-start)//8)
print('before', d[start-32:start].hex(' ',4))
print('after ', d[end:end+48].hex(' ',4))
types=collections.Counter(); 
for o in range(start,end,8):
    s,p=ent(o); types[(s>>28)]+=1
print(types)
s,p=ent(start); print('first',hex(s),hex(p)); s,p=ent(end-8); print('last',hex(s),hex(p))
