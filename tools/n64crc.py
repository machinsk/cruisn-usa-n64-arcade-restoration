# N64 boot checksum (CIC-NUS-6102/6101 family): covers ROM 0x1000-0x101000, stored at header 0x10 and 0x14.
import struct
def crc(rom, seed=0xF8CA4DDC):
    M = 0xffffffff
    t1 = t2 = t3 = t4 = t5 = t6 = seed
    for i in range(0x1000, 0x101000, 4):
        d = struct.unpack_from('>I', rom, i)[0]
        if ((t6 + d) & M) < t6: t4 = (t4 + 1) & M
        t6 = (t6 + d) & M
        t3 ^= d
        s = d & 0x1f
        r = ((d << s) | (d >> (32 - s))) & M if s else d
        t5 = (t5 + r) & M
        if t2 > d: t2 ^= r
        else: t2 ^= t6 ^ d
        t1 = (t1 + (t5 ^ d)) & M
    return (t6 ^ t4 ^ t3) & M, (t5 ^ t2 ^ t1) & M
def fix(rom):
    a, b = crc(rom); struct.pack_into('>II', rom, 0x10, a, b); return a, b
if __name__ == '__main__':
    import sys
    rom = open(sys.argv[1], 'rb').read()
    a, b = crc(rom); h = struct.unpack_from('>II', rom, 0x10)
    print(f'computed {a:08x} {b:08x}  header {h[0]:08x} {h[1]:08x}  match={ (a,b)==h }')
