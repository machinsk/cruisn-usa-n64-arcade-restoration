# Model assets (type 1): header [nverts-1][nuv-1][s16 nrecords] ..., then 6-byte records at 6*b0 + 4*b1 + 0x12:
# a group header [u32 texture id][nfaces][flags] (or [nfaces][flags][u32 id] when the record offset is 2 mod 4) followed by nfaces face records.
import struct
def groups(r, i):
    """[(texture id, nfaces, flags, record offset in ROM)] for model asset i, or None if it does not parse."""
    t, f, sz, off = r.E[i]; b = r.d[off:off + sz]
    if sz < 0x18: return None
    cnt = struct.unpack_from('>h', b, 2)[0]; s1 = 6 * b[0] + 4 * b[1] + 0x12; out = []; g = 0
    if cnt <= 0 or s1 + 6 * cnt > sz: return None
    while g < cnt:
        o = s1 + 6 * g
        if o & 2: n, fl, tex = struct.unpack_from('>BBI', b, o)      # header is laid out so the id stays 4-aligned
        else: tex, n, fl = struct.unpack_from('>IBB', b, o)
        if tex >= len(r.E) or r.E[tex][0] != 4: return None
        out.append((tex, n, fl, off + s1 + 6 * g)); g += 1 + n
    return out if g == cnt else None
