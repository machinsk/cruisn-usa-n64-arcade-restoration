# Part 04 - deer: the roadkill system's second, animated object type (hay bales in the shipped data, never spawned)
# becomes the arcade deer with its four walk frames. Needs parts 02 (system enabled) and 03 (gore debris ids).
# New assets go in unused ROM space and take over ids nothing reachable uses any more:
#   models 0x155a (the orphan deer quad), 0x1568-0x156a (hay-bale roadkill models); textures 0x16ff (old deer, only
#   used by 0x155a), 0x156b, 0x156c (hay-bale roadkill models), 0x1591; palette 0x155f (hay-only debris model);
#   deer pieces 0x1592-0x1597. None of these appear in any scene list or code table (0x156d does: scene 0x807).
import sys, struct
import numpy as np
from PIL import Image
sys.path.insert(0, 'tools')
from arcpal import load, region
B = 0x80590; T = B + 4; OV = 0x7ffe7470
NEW_AT = 0x7f4000
PAL_ARC = 0x7800; Y0 = 0x3a * 256 + 180          # walk frames start on arcade Iowa page 0x3a and run into 0x3b
FRAMES = [(0, 53, 83), (54, 57, 87), (112, 60, 83), (172, 65, 78)]   # (x, width, rows): boxes kept clear of the neighbouring sprites
SRC_H = 87; TW, TH = 40, 51                      # 40x51 CI8 = 2040 texels, just under the 2048 a paletted texture may use
MODELS = [0x155a, 0x1568, 0x1569, 0x156a]; TEXS = [0x16ff, 0x156b, 0x156c, 0x1591]; PAL_ID = 0x155f
QW, QH = 510, 650                                # billboard size in model units (the cow is about 590 x 525); 760 tall looked too big in play
# deer break-apart pieces: (model id, texture id, (x, y, w, h) on arcade page 0x3b, (tex w, tex h))
PIECES = [(0x1592, 0x1595, (2, 78, 37, 45), (32, 40)),       # antler chunk
          (0x1593, 0x1596, (176, 86, 48, 33), (48, 32)),     # head
          (0x1594, 0x1597, (206, 127, 36, 54), (32, 48))]    # head with antlers
PIECE_PAGE = 0x3b * 256
HAY_LIST = 0x8004535c - OV; DEBRIS_LIST = 0x800453ec - OV

def entry(typ, size, off):
    return struct.pack('>II', typ << 28 | size, ((size + 255) // 256 & 0xff) << 24 | (off - B))

def apply(rom, r):
    tex, pal = load('mame/dump/w80_0078')
    imgs = []
    for x, w, h in FRAMES:
        rows = region(tex, x, Y0, w, h); a = np.zeros((h, w, 4), np.uint8)
        for j, row in enumerate(rows):
            for i, p in enumerate(row):
                if p: a[j, i] = (*pal[(PAL_ARC + p) & 0x7fff], 255)
        ys, xs = np.nonzero(a[:, :, 3]); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        s = TH / SRC_H                                   # one scale for every frame
        im = Image.fromarray(a, 'RGBA').resize((max(1, round(a.shape[1] * s)), max(1, round(a.shape[0] * s))), Image.LANCZOS)
        c = Image.new('RGBA', (TW, TH), (0, 0, 0, 0)); c.paste(im, (max((TW - im.width) // 2, 0), TH - im.height))   # feet on the bottom edge
        b = np.asarray(c).copy(); b[:, :, 3] = np.where(b[:, :, 3] >= 128, 255, 0); imgs.append(b)
    pimgs = []
    for mid, tid, (x, y, w, h), (W, H) in PIECES:
        rows = region(tex, x, PIECE_PAGE + y, w, h); a = np.zeros((h, w, 4), np.uint8)
        for j, row in enumerate(rows):
            for i, p in enumerate(row):
                if p: a[j, i] = (*pal[(PAL_ARC + p) & 0x7fff], 255)
        if mid == 0x1594: a[33:, :15] = 0; a[:7, 28:] = 0       # blood drops and a neighbouring sprite inside the box
        b = np.asarray(Image.fromarray(a, 'RGBA').resize((W, H), Image.LANCZOS)).copy()
        b[:, :, 3] = np.where(b[:, :, 3] >= 128, 255, 0); pimgs.append(b)
    opaque = np.concatenate([b[b[:, :, 3] > 0][:, :3] for b in imgs + pimgs])
    q = Image.fromarray(opaque.reshape(1, -1, 3), 'RGB').quantize(colors=255, method=Image.MEDIANCUT, dither=Image.NONE)
    p5 = np.clip(np.round(np.array(q.getpalette()[:255 * 3], np.int32).reshape(-1, 3) / 255 * 31), 0, 31).astype(np.int32)
    p8 = p5 * 255 // 31
    assert not any(rom[NEW_AT:NEW_AT + 0x4000]), 'the space for the new assets is not empty'
    at = NEW_AT
    def add(aid, typ, blob):
        nonlocal at
        rom[at:at + len(blob)] = blob; rom[T + 8 * aid:T + 8 * aid + 8] = entry(typ, len(blob), at)
        at += (len(blob) + 15) & ~15
    words = [0] + [int(c[0] << 11 | c[1] << 6 | c[2] << 1 | 1) for c in p5]; words += [0] * (256 - len(words))
    add(PAL_ID, 3, bytes.fromhex('0000000100000001') + struct.pack('>256H', *words))
    for tid, b in list(zip(TEXS, imgs)) + [(p[1], b) for p, b in zip(PIECES, pimgs)]:
        px = b[:, :, :3].astype(np.int32).reshape(-1, 1, 3)
        idx = ((px - p8[None]) ** 2).sum(axis=2).argmin(axis=1) + 1; idx[b[:, :, 3].reshape(-1) == 0] = 0
        add(tid, 4, struct.pack('>BBHHH', b.shape[1] // 4, b.shape[0], 1, 0, PAL_ID) + idx.astype(np.uint8).tobytes())
    # piece models: the single-texture debris shape (clean 0x155c, three crossed quads, 16x19 texels) with its own texture
    src = r.E[0x155c]
    for mid, tid, _, (W, H) in PIECES:
        m = bytearray(r.d[src[3]:src[3] + src[2]]); nv, nuv = m[0] + 1, m[1] + 1; uv = 8 + 6 * nv; rec = uv + 4 * nuv
        for k in range(nuv):
            u, v = struct.unpack_from('>2h', m, uv + 4 * k); struct.pack_into('>2h', m, uv + 4 * k, round(u * W / 16), round(v * H / 19))
        assert struct.unpack_from('>I', m, rec)[0] == 0x170f; struct.pack_into('>I', m, rec, tid)
        add(mid, 1, bytes(m))
    # one upright quad per frame, origin at the feet (same layout as the cow billboard 0x15b7)
    cow = r.E[0x15b7]; assert cow[2] == 66
    for mid, tid in zip(MODELS, TEXS):
        m = bytearray(r.d[cow[3]:cow[3] + 66]); assert m[:4] == bytes.fromhex('03030003')
        struct.pack_into('>12h', m, 8, -QW // 2, 0, 0, QW // 2, 0, 0, QW // 2, QH, 0, -QW // 2, QH, 0)
        struct.pack_into('>8h', m, 32, 0, TH * 64, TW * 64, TH * 64, TW * 64, 0, 0, 0)
        assert struct.unpack_from('>I', m, 48)[0] == 0x1731; struct.pack_into('>I', m, 48, tid)
        m[54:66] = bytes.fromhex('000102000102' '020300020300')
        add(mid, 1, bytes(m))
    # the animated type's model list: four walk frames (entries 4-5 repeat 0-1; the animation now cycles 4)
    # entries 4-5 (and the old terminator, below) hold the deer's own debris pieces
    for k, mid in enumerate(MODELS + [PIECES[0][0], PIECES[1][0]]):
        assert struct.unpack_from('>I', rom, HAY_LIST + 16 * k)[0] == 0x1568 + k
        struct.pack_into('>I', rom, HAY_LIST + 16 * k, mid)
    # the deer's debris table: 17 {ref, flag} pairs; mix its own pieces with the meat chunks
    P = [0x8004535c + 16 * k + 4 for k in (4, 5, 6)]; SLAB, RIB, LEG = 0x80045420, 0x80045410, 0x80045440
    o = 0x800454fc - OV; old = struct.unpack_from('>34I', rom, o); assert old[0] == RIB and old[-2] == LEG and struct.unpack_from('>I', rom, o + 136)[0] == 0
    refs = [P[0], P[1], SLAB, P[2], P[0], LEG, P[1], P[2], SLAB, P[0], RIB, P[1], P[2], P[0], SLAB, LEG, P[1]]
    for k, ref in enumerate(refs): struct.pack_into('>I', rom, o + 8 * k, ref)
    assert struct.unpack_from('>I', rom, DEBRIS_LIST + 16)[0] == 0x155f; struct.pack_into('>I', rom, DEBRIS_LIST + 16, 0x155c)
    o = 0x800412a8 - OV; assert struct.unpack_from('>I', rom, o)[0] == 0x24010006; struct.pack_into('>I', rom, o, 0x24010004)
    o = 0x80045460 - OV; assert struct.unpack_from('>f', rom, o)[0] == 50.0; struct.pack_into('>f', rom, o, 8.0)   # height offset, as the cow
    # loader: the deer list is followed directly by the cow list, so turn the terminator between them into one more
    # entry and have the loader start at the deer list; one walk then builds both.
    o = 0x800453bc - OV; assert struct.unpack_from('>4i', rom, o) == (-1, 0, 0, 0); struct.pack_into('>I', rom, o, PIECES[2][0])
    o = 0x80040cb4 - OV; assert struct.unpack_from('>I', rom, o)[0] == 0x248453cc; struct.pack_into('>I', rom, o, 0x2484535c)   # (part 02's loader)
    # hit handler: the animated type also started a hay-dust effect (0x80040070, effect 3) that is not set up; skip it
    o = 0x8004211c - OV; assert struct.unpack_from('>I', rom, o)[0] == 0x1300002e; struct.pack_into('>I', rom, o, 0x1000002e)
    # spawner: pick the type from the clock's low bit each time it rolls (cow / deer alternate)
    o = 0x80041300 - OV
    assert struct.unpack_from('>13I', rom, o) == (0x8e180000, 0xac620000, 0x3c013f00, 0x5700000a, 0x3c01bfe0, 0x44816000,
                                                 0x0c040c77, 0, 0x10400004, 0x24190001, 0xae190000, 0x0c0106ad, 0xae600000)
    struct.pack_into('>13I', rom, o,
                     0x8e180000,   # lw    $t8, ($s0)          animal active?
                     0xac620000,   # sw    $v0, ($v1)          last roll time
                     0x1700000a,   # bnez  $t8, skip
                     0x30480001,   #  andi $t0, $v0, 1
                     0xae280000,   # sw    $t0, ($s1)          type = time & 1
                     0x3c013f00,   # lui   $at, 0x3f00
                     0x0c040c77,   # jal   0x801031dc          50% chance
                     0x44816000,   #  mtc1 $at, $f12
                     0x10400004,   # beqz  $v0, skip
                     0x00000000,   #  nop
                     0xae020000,   # sw    $v0, ($s0)          active = 1
                     0x0c0106ad,   # jal   0x80041ab4          spawn
                     0xae600000)   #  sw   $zero, ($s3)
