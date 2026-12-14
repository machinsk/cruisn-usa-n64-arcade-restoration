import sys,json,re
d=open(sys.argv[1],'rb').read()
tag=sys.argv[2]; lo=int(sys.argv[3],0); hi=int(sys.argv[4],0)
J=json.load(open(f'out/refs_{tag}.json')); base=J['base']
n=0
for k,v in sorted(J['refs'].items()):
    a=int(k,16); o=a-base
    if lo<=o<hi:
        m=re.match(rb'[\x20-\x7e\n]{3,60}\x00',d[o:o+64])
        if m: print(f'{k} rom={o:06x} {m.group()[:-1]!r:40} <- {[hex(x) for x in v[:4]]}'); n+=1
print(n)
