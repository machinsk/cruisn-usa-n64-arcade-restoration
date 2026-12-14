# Disassemble the N64 code segment and record lui/addiu|ori|load address references.
import sys, struct, json, collections
from capstone import *
d=open(sys.argv[1],'rb').read()
START=int(sys.argv[2],0); END=int(sys.argv[3],0); BASE=int(sys.argv[4],0); TAG=sys.argv[5]; ENTRY=0
md=Cs(CS_ARCH_MIPS, CS_MODE_MIPS64|CS_MODE_BIG_ENDIAN); md.detail=False
out=open(f'out/disasm_{TAG}.txt','w')
refs=collections.defaultdict(list)   # target -> [pc]
calls=collections.defaultdict(list)
funcs=set()
regs={}
valid=0; total=0
for off in range(START,END,4):
    pc=BASE+off; w=struct.unpack('>I',d[off:off+4])[0]; total+=1
    ins=next(md.disasm(d[off:off+4],pc),None)
    if ins is None:
        out.write(f'{pc:08x} {off:06x} .word {w:08x}\n'); continue
    valid+=1
    out.write(f'{pc:08x} {off:06x} {ins.mnemonic} {ins.op_str}\n')
    op=w>>26; rs=(w>>21)&31; rt=(w>>16)&31; imm=w&0xffff; simm=imm-0x10000 if imm&0x8000 else imm
    if op==0x0f: regs[rt]=(imm<<16,pc)
    elif op in (0x09,0x0d) and rs in regs and pc-regs[rs][1]<=40:   # addiu / ori
        t=(regs[rs][0]+simm)&0xffffffff if op==0x09 else regs[rs][0]|imm
        refs[t].append(pc)
        if rt==rs: del regs[rs]
    elif op in (0x20,0x21,0x23,0x24,0x25,0x28,0x29,0x2b,0x31,0x35,0x39,0x3d,0x37,0x3f) and rs in regs and pc-regs[rs][1]<=40:
        refs[(regs[rs][0]+simm)&0xffffffff].append(pc)
    if op==0x03:
        t=(pc&0xf0000000)|((w&0x3ffffff)<<2); calls[t].append(pc); funcs.add(t)
    if w==0x03e00008: regs={}
print('entry',hex(ENTRY),'base',hex(BASE),'valid',valid,total,'funcs',len(funcs),'refs',len(refs))
json.dump({'base':BASE,'refs':{f'{k:08x}':v for k,v in refs.items()},'calls':{f'{k:08x}':v for k,v in calls.items()}},open(f'out/refs_{TAG}.json','w'))
