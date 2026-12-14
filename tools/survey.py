import sys, math, re, collections
d = open(sys.argv[1],'rb').read()
print('size', len(d))
# entropy per 64K block
def ent(b):
    c = collections.Counter(b); n=len(b)
    return -sum(v/n*math.log2(v/n) for v in c.values())
row=[]
for o in range(0,len(d),0x10000):
    b=d[o:o+0x10000]
    e = ent(b); ff = b.count(0xff)/len(b); z=b.count(0)/len(b)
    row.append((o,e,ff,z))
prev=None
for o,e,ff,z in row:
    tag = 'pad' if ff>0.99 or z>0.99 else ('hi' if e>7.5 else ('mid' if e>6 else 'low'))
    print(f'{o:07x} ent={e:4.2f} ff={ff:.2f} z={z:.2f} {tag}')
for sig in [b'Yaz0',b'MIO0',b'Yay0',b'\x1f\x8b\x08',b'LZSS',b'PK\x03\x04',b'RNC',b'BZh']:
    print(sig, [hex(m.start()) for m in re.finditer(re.escape(sig), d)][:12], len(re.findall(re.escape(sig), d)))
