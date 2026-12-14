# Part 03 - gore debris: the cow breaks into the arcade's meat chunks instead of straw.
# The straw textures (0x170f-0x1711) are shared with other models, so the cow's four debris models (0x155b-0x155e,
# only reachable from the roadkill debris tables) are repointed at three new textures + one palette. The new assets
# live in unused ROM space and take over asset ids that nothing reachable uses:
#   0x15df palette + 0x1701 texture (only used by orphan model 0x1558), 0x1558 itself, and 0x14db (hay-only debris).
import sys, struct
import numpy as np
from PIL import Image
sys.path.insert(0, 'tools')
from arcpal import load, region
from models import groups
B = 0x80590; T = B + 4
NEW_AT = 0x7f0000                      # free (zero-filled) ROM space
PAL_ID, PAL_ARC = 0x15df, 0x7800
PAGE = 0x3b * 256                      # arcade Iowa texture page holding the deer + gore sprites
# new texture id: (x, y, w, h) on the arcade page, (w, h) of the N64 texture, straw texture it replaces
TEX = {0x1701: ((28, 126, 58, 36), (32, 38), 0x170f),      # meat slab
       0x1558: ((86, 127, 38, 19), (32, 32), 0x1710),      # rib strip
       0x14db: ((236, 110, 20, 50), (32, 46), 0x1711)}     # bloody leg
MODELS = [0x155b, 0x155c, 0x155d, 0x155e]
DEBRIS_LIST = 0x800453ec - 0x7ffe7470  # the loader builds every model in this list; 0x14db and 0x155f are hay-only

def entry(typ, size, off):
    return struct.pack('>II', typ << 28 | size, ((size + 255) // 256 & 0xff) << 24 | (off - B))

def apply(rom, r):
    tex, pal = load('mame/dump/w80_0078')
    imgs = {}
    for tid, ((x, y, w, h), (W, H), _) in TEX.items():
        rows = region(tex, x, PAGE + y, w, h)
        a = np.zeros((h, w, 4), np.uint8)
        for j, row in enumerate(rows):
            for i, p in enumerate(row):
                if p: a[j, i] = (*pal[(PAL_ARC + p) & 0x7fff], 255)
        if tid == 0x14db: a[34:, :7] = 0                    # a neighbouring sprite pokes into the leg's box
        im = Image.fromarray(a, 'RGBA').resize((W, H), Image.LANCZOS)
        b = np.asarray(im).copy(); b[:, :, 3] = np.where(b[:, :, 3] >= 128, 255, 0); imgs[tid] = b
    opaque = np.concatenate([b[b[:, :, 3] > 0][:, :3] for b in imgs.values()])
    q = Image.fromarray(opaque.reshape(1, -1, 3), 'RGB').quantize(colors=255, method=Image.MEDIANCUT, dither=Image.NONE)
    p5 = np.clip(np.round(np.array(q.getpalette()[:255 * 3], np.int32).reshape(-1, 3) / 255 * 31), 0, 31).astype(np.int32)
    p8 = p5 * 255 // 31
    assert not any(rom[NEW_AT:NEW_AT + 0x4000]), 'the space for the new assets is not empty'
    at = NEW_AT
    def add(aid, typ, blob):
        nonlocal at
        rom[at:at + len(blob)] = blob; rom[T + 8 * aid:T + 8 * aid + 8] = entry(typ, len(blob), at)
        at += (len(blob) + 15) & ~15
    assert r.E[PAL_ID][0] == 3 and r.E[0x1701][0] == 4 and r.tex(0x1701)['pal'] == PAL_ID
    words = [0] + [int(c[0] << 11 | c[1] << 6 | c[2] << 1 | 1) for c in p5]; words += [0] * (256 - len(words))
    add(PAL_ID, 3, bytes.fromhex('0000000100000001') + struct.pack('>256H', *words))
    for tid, (_, (W, H), _) in TEX.items():
        b = imgs[tid]; px = b[:, :, :3].astype(np.int32).reshape(-1, 1, 3)
        idx = ((px - p8[None]) ** 2).sum(axis=2).argmin(axis=1) + 1; idx[b[:, :, 3].reshape(-1) == 0] = 0
        add(tid, 4, struct.pack('>BBHHH', W // 4, H, 1, 0, PAL_ID) + idx.astype(np.uint8).tobytes())
    # repoint the cow debris models and double their texel coordinates (the new textures are twice the straw ones)
    swap = {old: new for new, (_, _, old) in TEX.items()}
    for m in MODELS:
        t, f, sz, off = r.E[m]; nuv = rom[off + 1] + 1; uv = off + 8 + 6 * (rom[off] + 1)
        for tx, n, fl, o in groups(r, m):
            struct.pack_into('>I', rom, o + (2 if (o - off) & 2 else 0), swap[tx])
        for k in range(nuv):
            u, v = struct.unpack_from('>2h', rom, uv + 4 * k); struct.pack_into('>2h', rom, uv + 4 * k, u * 2, v * 2)
    # the debris list must not ask for the two ids that are no longer models
    for k, want in enumerate((0x14db, 0x155f)):
        o = DEBRIS_LIST + 16 * k; assert struct.unpack_from('>I', rom, o)[0] == want
    struct.pack_into('>I', rom, DEBRIS_LIST, 0x155b)
