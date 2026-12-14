# Part 05 - hot-tub ending: the N64 ending keeps the arcade's White House roof scene and the tub but parks the
# player's car on it. This removes the car, raises and recolours the tub (orange, presidential seal, blue water) and
# puts the president and two bikini women back in it, animated with the ending's own animated-object system
# (the one that turns the agents' heads): his head changes frame, one woman sways, the water bubbles.
#
# How: new quad models are appended to the ending's scene list (asset 0x2e9b) and new entries to its object table.
# The original handle array (28 slots) and object table (7 entries) are too small, so both move into always-loaded
# RAM that is otherwise only used when the game has already crashed: the fault handler's register-dump printer
# (boot segment 0x801049b8-0x80104cbc), which is stubbed out.
# New art lives in unused ROM space under ids that tools/orphans.py reports as unreferenced.
import sys, struct, colorsys, math
import numpy as np
from PIL import Image
sys.path.insert(0, 'tools')
from arcpal import load, region
from models import groups
B = 0x80590; T = B + 4; OVB = 0x7ffc7150; BOOT = 0x800ff000
NEW_AT = 0x760000; NEW_END = 0x770000      # zero-filled ROM space (0x750000-0x7f0000 is free)
PAL_ID = 0x229f; TRUCK_PAL = 0x1809
TEX = dict(torso_l=0x2349, torso_r=0x234a, head1=0x234b, woman_a=0x234c, head2=0x234d, seal=0x234e, woman_c=0x234f,
           water1=0x2351, water2=0x2352, water3=0x2355,
           dancer1=0x2356, dancer2=0x2357, dancer3=0x2358,
           bed=0x2362, rim=0x2364, wheel=0x2335, tyre=0x2336, mesh=0x2337, tail=0x2359, cab_back=0x235b, side_rear=0x235c, side_cab=0x235d, bumper=0x235e, top=0x235f, pipe=0x2360, head3=0x2361)
TRUCK_TEX = ('bed', 'tail', 'cab_back', 'side_rear', 'side_cab', 'bumper', 'top', 'pipe')
MODEL = dict(water1=0x22a4, water2=0x22a5, water3=0x22a6, body=0x22a8, head1=0x22a9, head2=0x22aa, head3=0x22ab, gate=0x22b1,
             woman_a1=0x22ac, woman_a2=0x22ad, dancer1=0x22ae, dancer2=0x22af, dancer3=0x22b0)
SCENE = 0x2e9b; TUB = 0x2eab; LIFT = 45                        # ground clearance, so the tyres show under the bumper
RIM_OLD, RIM_NEW = 711, 880 + LIFT      # flush with the bed rail: the arcade tub is sunk into the bed     # raise the tub wall; the water surface shares its top vertices
UNIT = 1.1                                                    # model units per arcade pixel
TUB_POS = (30 << 16, 0, (-160 << 16) & 0xffffffff)            # where the ending code draws the tub (16.16)
CAVE = 0x801049c0; NBUF = 40                                  # handle array, then object table, then animation lists
OLD_TABLE, OLD_END = 0x80042b04, 0x80042bac

def entry(typ, size, off):
    return struct.pack('>II', typ << 28 | size, ((size + 255) // 256 & 0xff) << 24 | (off - B))

def sprite(tex, pal, page, x, y, w, h, base):
    rows = region(tex, x, page * 256 + y, w, h); a = np.zeros((h, w, 4), np.uint8)
    for j, row in enumerate(rows):
        for i, p in enumerate(row):
            if p: a[j, i] = (*pal[(base + p) & 0x7fff], 255)
    return a

def fit(a, W, H):
    b = np.asarray(Image.fromarray(a, 'RGBA').resize((W, H), Image.LANCZOS)).copy()
    b[:, :, 3] = np.where(b[:, :, 3] >= 128, 255, 0); return b

def recolour(rom, r, pid, hue, sat, lo=0.0, hi=1.0):
    """Keep a palette's brightness but give every colour one hue (tub sides orange, water blue)."""
    t, f, sz, off = r.E[pid]; assert t == 3
    for k in range((sz - 8) // 2):
        v = struct.unpack_from('>H', rom, off + 8 + 2 * k)[0]
        if not v & 1: continue
        lum = (0.3 * (v >> 11 & 31) + 0.59 * (v >> 6 & 31) + 0.11 * (v >> 1 & 31)) / 31
        rr, gg, bb = colorsys.hls_to_rgb(hue, lo + (hi - lo) * lum, sat)
        struct.pack_into('>H', rom, off + 8 + 2 * k, round(rr * 31) << 11 | round(gg * 31) << 6 | round(bb * 31) << 1 | 1)

GROUND = 676; SCALE = 0.44; TUB_R = 0.8   # (tub narrowed to sit inside the bed)
#        # the N64 camera ends much closer than the arcade's, so the truck + tub + figures are built at half size
FIG = 1.45                       # the figures are this much larger against the truck in the arcade frame
def model(verts, uvs, grp, scale=None, grow=None):
    """Serialise a model: grp = [(texture id, flag, [6-byte face records])]; scale shrinks it about the ground under the tub."""
    if grow: verts = [(round(x * FIG), round(grow + (y - grow) * FIG), z) for x, y, z in verts]     # about the waterline
    if scale: verts = [(round(x * scale), round(GROUND + (y - GROUND) * scale), round(z * scale)) for x, y, z in verts]
    assert len(verts) <= 256 and len(uvs) <= 256
    out = bytearray(struct.pack('>BBh4x', len(verts) - 1, len(uvs) - 1, sum(1 + len(fc) for _, _, fc in grp)))
    for v in verts: out += struct.pack('>3h', *v)
    for u in uvs: out += struct.pack('>2h', *u)
    for tx, fl, faces in grp:
        out += struct.pack('>BBI', len(faces), fl, tx) if len(out) & 2 else struct.pack('>IBB', tx, len(faces), fl)
        for fc in faces: out += fc
    return bytes(out)

def apply(rom, r):
    tex, pal = load('mame/dump/dcc_0240')
    # --- art (all cut off at the waterline: the figures are drawn over the tub with no depth test) -----------------
    torso = sprite(tex, pal, 0x34, 0, 0, 240, 60, 0x5f00); torso[22:, 164:] = 0      # a wood-panel texture shares the box
    torso[30:, :80] = 0                               # ...and the profile woman's head, lower left
    torso[:8, 82:158] = 0                             # ...and so do the chins of the head sprites stored just above
    head1 = sprite(tex, pal, 0x34, 204, 72, 39, 57, 0x5f00); head2 = sprite(tex, pal, 0x34, 2, 152, 41, 55, 0x5f00)
    head3 = sprite(tex, pal, 0x33, 88, 217, 35, 47, 0x5f00)     # one of the three heads stored across the page boundary
    wa = sprite(tex, pal, 0x35, 20, 24, 103, 135, 0x5f00); wc = sprite(tex, pal, 0x34, 0, 32, 73, 92, 0x5f00)
    wa[122:, :46] = 0                                 # another sprite starts under woman A's arm
    water = [sprite(tex, pal, 0x33, x, y, 98, 54, 0x5f00) for x, y in ((0, 22), (100, 22), (0, 88))]
    # background dancers: three frames of the finish-line dancer (page 0x22, its own palette), full body
    dancers = []
    for x, w in ((0, 42), (118, 35), (216, 40)):
        a = sprite(tex, pal, 0x22, x, 38, w, 104, 0x3b00); ys, xs = np.nonzero(a[:, :, 3]); a = a[ys.min():ys.max() + 1]
        c = np.zeros((a.shape[0], 44, 4), np.uint8); c[:, (44 - w) // 2:(44 - w) // 2 + w] = a; dancers.append(c)
    DH = max(d.shape[0] for d in dancers)
    dancers = [np.concatenate([np.zeros((DH - d.shape[0], 44, 4), np.uint8), d]) for d in dancers]     # feet on the bottom edge
    # the seal is stored as a right half and a bottom half; the missing top-left quarter is the top-right mirrored
    S0 = 0x3b * 256 + 150
    right = sprite(tex, pal, 0, 204, S0 + 58, 52, 106, 0x6200); bottom = sprite(tex, pal, 0, 0, S0 + 134, 106, 52, 0x6200)
    seal = np.zeros((106, 104, 4), np.uint8)
    seal[:, 52:] = right; seal[54:, :52] = bottom[:, :52]; seal[:54, :52] = right[:54, ::-1]
    # the orange pickup the tub sits in (page 0x3c, plus the side view that starts on page 0x3b)
    side = sprite(tex, pal, 0x3b, 0, 190, 192, 92, 0x6200)
    bsrc = sprite(tex, pal, 0x3c, 122, 128, 134, 30, 0x6200)           # lights at x=14 and x=82: rebuild it symmetric about x=48
    plain = np.repeat(bsrc[:, 96:110], 3, axis=1)                      # pad both ends so the lights sit near the middle, as on the arcade truck
    bump = np.concatenate([plain, bsrc[:, :96], plain[:, ::-1]], axis=1)
    wheel = sprite(tex, pal, 0x3b, 184, 126, 67, 67, 0x6200)
    truck = dict(wheel=fit(wheel, 32, 32), tyre=fit(wheel[3:15, 16:50], 16, 8), mesh=fit(sprite(tex, pal, 0x3b, 120, 182, 40, 28, 0x6200), 32, 16),
                 tail=fit(sprite(tex, pal, 0x3c, 171, 67, 85, 61, 0x6200), 64, 32), cab_back=fit(sprite(tex, pal, 0x3c, 0, 84, 88, 79, 0x6200), 48, 40),
                 side_rear=fit(side[:, 100:], 48, 40), side_cab=fit(side[:, :100], 48, 40), bumper=fit(bump, 64, 16), bed=fit(sprite(tex, pal, 0x3b, 124, 152, 52, 26, 0x6200), 32, 16),
                 top=fit(sprite(tex, pal, 0x3c, 0, 0, 122, 27, 0x6200), 64, 16), pipe=fit(sprite(tex, pal, 0x3c, 88, 158, 168, 13, 0x6200), 64, 8))
    t = fit(torso, 128, 32)
    imgs = dict(torso_l=t[:, :64], torso_r=t[:, 64:], head1=fit(head1, 24, 32), head2=fit(head2, 24, 32), head3=fit(head3, 24, 32),
                woman_a=fit(wa, 40, 51), woman_c=fit(wc, 32, 40), seal=fit(seal, 40, 40), rim=fit(sprite(tex, pal, 0x33, 232, 16, 18, 60, 0x5f00), 16, 32),
                water1=fit(water[0], 48, 24), water2=fit(water[1], 48, 24), water3=fit(water[2], 48, 24),
                dancer1=fit(dancers[0], 32, 64), dancer2=fit(dancers[1], 32, 64), dancer3=fit(dancers[2], 32, 64))
    opaque = np.concatenate([b[b[:, :, 3] > 0][:, :3] for b in imgs.values()])
    q = Image.fromarray(opaque.reshape(1, -1, 3), 'RGB').quantize(colors=255, method=Image.MEDIANCUT, dither=Image.NONE)
    p5 = np.clip(np.round(np.array(q.getpalette()[:255 * 3], np.int32).reshape(-1, 3) / 255 * 31), 0, 31).astype(np.int32)
    p8 = p5 * 255 // 31
    assert not any(rom[NEW_AT:NEW_END]), 'the space for the new assets is not empty'
    at = NEW_AT
    def add(aid, typ, blob):
        nonlocal at
        assert at + len(blob) <= NEW_END, 'out of room for new assets'
        rom[at:at + len(blob)] = blob; rom[T + 8 * aid:T + 8 * aid + 8] = entry(typ, len(blob), at)
        at += (len(blob) + 15) & ~15
    words = [0] + [int(c[0] << 11 | c[1] << 6 | c[2] << 1 | 1) for c in p5]; words += [0] * (256 - len(words))
    add(PAL_ID, 3, bytes.fromhex('0000000100000001') + struct.pack('>256H', *words))
    def textures(group, pid, p8_):
        for name, b in group.items():
            px = b[:, :, :3].astype(np.int32).reshape(-1, 1, 3)
            idx = ((px - p8_[None]) ** 2).sum(axis=2).argmin(axis=1) + 1; idx[b[:, :, 3].reshape(-1) == 0] = 0
            add(TEX[name], 4, struct.pack('>BBHHH', b.shape[1] // 4, b.shape[0], 1, 0, pid) + idx.astype(np.uint8).tobytes())
    textures(imgs, PAL_ID, p8)
    opaque = np.concatenate([b[b[:, :, 3] > 0][:, :3] for b in truck.values()])                    # the truck gets its own palette
    q = Image.fromarray(opaque.reshape(1, -1, 3), 'RGB').quantize(colors=255, method=Image.MEDIANCUT, dither=Image.NONE)
    t5 = np.clip(np.round(np.array(q.getpalette()[:255 * 3], np.int32).reshape(-1, 3) / 255 * 31), 0, 31).astype(np.int32)
    words = [0] + [int(c[0] << 11 | c[1] << 6 | c[2] << 1 | 1) for c in t5]; words += [0] * (256 - len(words))
    add(TRUCK_PAL, 3, bytes.fromhex('0000000100000001') + struct.pack('>256H', *words)); textures(truck, TRUCK_PAL, t5 * 255 // 31)
    imgs.update(truck)

    # --- models (tub-local coordinates) --------------------------------------------------------------------------------
    def quads(*specs):
        """specs: (texture name, x0, x1, y0, y1, z0[, z1]) -> upright quads facing +z, the camera side."""
        verts, uvs, grp = [], [], []
        for name, x0, x1, y0, y1, z0, *rest in specs:
            z1 = rest[0] if rest else z0; b = imgs[name]; W, H = b.shape[1] * 64, b.shape[0] * 64; v = len(verts); u = len(uvs)
            verts += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z1), (x0, y1, z1)]; uvs += [(0, H), (W, H), (W, 0), (0, 0)]
            grp.append((TEX[name], 1, [bytes([v, v + 1, v + 2, u, u + 1, u + 2]), bytes([v + 2, v + 3, v, u + 2, u + 3, u])]))
        return verts, uvs, grp
    wy = RIM_NEW
    # The N64 camera looks level where the arcade's looks down into the bed, so the bed floor and the water are tipped
    # up towards the back to show their tops the same way; the figures stand where that slope passes the tub's middle.
    TILT = 80; ZR_, ZC_ = 175, -175
    def rise(z): return round(TILT * (ZR_ - z) / (ZR_ - ZC_))
    fy = wy + rise(20)
    # tub: original geometry with the rim raised, plus the seal on the front wall
    t_, f_, sz, off = r.E[TUB]; m = r.d[off:off + sz]; nv, nuv = m[0] + 1, m[1] + 1
    verts = [list(struct.unpack_from('>3h', m, 8 + 6 * k)) for k in range(nv)]
    uvs = [struct.unpack_from('>2h', m, 8 + 6 * nv + 4 * k) for k in range(nuv)]
    for v in verts:
        if v[1] == RIM_OLD: v[1] = RIM_NEW
        v[0] = round(v[0] * TUB_R); v[2] = round(v[2] * TUB_R)
    grp = [(tx, fl, [r.d[o + 6 * (k + 1):o + 6 * (k + 2)] for k in range(n)]) for tx, n, fl, o in groups(r, TUB)]
    def panel(name, p0, p1, p2, p3, flip=False, turn=False):
        """Free quad p0=bottom-left .. p3=top-left as seen from its visible side; both windings, in case faces are culled."""
        b = imgs[name]; W, H = b.shape[1] * 64, b.shape[0] * 64
        uv = [(0, H), (W, H), (W, 0), (0, 0)]
        if flip: uv = [uv[1], uv[0], uv[3], uv[2]]
        if turn: uv = [uv[1], uv[2], uv[3], uv[0]]                       # texture rotated a quarter turn (for the upright pipes)
        return name, [p0, p1, p2, p3], uv
    def build(panels, v0=0, u0=0):
        vs, us, gs = [], [], []
        for name, pts, uv in panels:
            v = v0 + len(vs); u = u0 + len(us); vs += pts; us += uv
            gs.append((TEX[name], 1, [bytes([v, v + 1, v + 2, u, u + 1, u + 2]), bytes([v + 2, v + 3, v, u + 2, u + 3, u]),
                                      bytes([v + 2, v + 1, v, u + 2, u + 1, u]), bytes([v, v + 3, v + 2, u, u + 3, u + 2])]))
        return vs, us, gs
    # truck, back part: cab and bed sides, painted before the tub that stands in the bed
    HW, CW = 215, 150                                    # half widths of the bed and of the (narrower) cab
    ZR, ZC, ZF = 175, -175, -430                         # z of the tailgate, the cab's rear wall and its front
    YU, Y0, YB, YC, YP = (y + LIFT for y in (690, 733, 880, 1080, 1110))
    WR = 60                                              # wheel radius
    def disc(x, z): return panel('wheel', (x, GROUND, z - WR), (x, GROUND, z + WR), (x, GROUND + 2 * WR, z + WR), (x, GROUND + 2 * WR, z - WR))       # bumper bottom, tailgate bottom, bed rail, cab roof, top of the stacks
    back = [disc(-HW - 2, ZF + 90), disc(HW + 2, ZF + 90),        # front wheels
            panel('side_cab', (-CW, Y0, ZF), (-CW, Y0, ZC), (-CW, YC, ZC), (-CW, YC, ZF)),
            panel('side_cab', (CW, Y0, ZF), (CW, Y0, ZC), (CW, YC, ZC), (CW, YC, ZF)),
            panel('top', (-CW, YC, ZC), (CW, YC, ZC), (CW, YC, ZF), (-CW, YC, ZF)),
            panel('top', (-HW, Y0, ZC), (HW, Y0, ZC), (HW, YB + TILT, ZC), (-HW, YB + TILT, ZC)),               # front wall of the bed
            panel('cab_back', (-CW, YB, ZC), (0, YB, ZC), (0, YC, ZC), (-CW, YC, ZC)),
            panel('cab_back', (0, YB, ZC), (CW, YB, ZC), (CW, YC, ZC), (0, YC, ZC), flip=True),
            panel('pipe', (-HW + 6, YB, ZC + 14), (-HW + 28, YB, ZC + 14), (-HW + 28, YP, ZC + 14), (-HW + 6, YP, ZC + 14), turn=True),
            panel('pipe', (HW - 28, YB, ZC + 14), (HW - 6, YB, ZC + 14), (HW - 6, YP, ZC + 14), (HW - 28, YP, ZC + 14), turn=True),
            panel('side_rear', (-HW, Y0, ZC), (-HW, Y0, ZR), (-HW, YB, ZR), (-HW, YB + TILT, ZC)),
            panel('side_rear', (HW, Y0, ZC), (HW, Y0, ZR), (HW, YB, ZR), (HW, YB + TILT, ZC))]
    bv, bu, bg = build(back, len(verts), len(uvs))
    floor = [panel('bed', (-HW, YB + 1, ZR), (HW, YB + 1, ZR), (HW, YB + 1 + TILT, ZC), (-HW, YB + 1 + TILT, ZC))]
    # the tub's light-blue rim: a ring around the water, lying on the tilted floor
    R0, R1 = 168 * TUB_R - 4, 168 * TUB_R + 34
    pt = lambda rad, a: (round(rad * math.cos(a)), YB + 2 + rise(round(rad * math.sin(a))), round(rad * math.sin(a)))
    for i in range(8):
        a0, a1 = i * math.pi / 4 + math.pi / 8, (i + 1) * math.pi / 4 + math.pi / 8
        floor.append(panel('rim', pt(R0, a0), pt(R0, a1), pt(R1, a1), pt(R1, a0)))     # bed floor around the sunken tub
    fv, fu, fg = build(floor, len(verts) + len(bv), len(uvs) + len(bu))
    add(TUB, 2, model(verts + bv + fv, uvs + bu + fu, bg + grp + fg, SCALE))
    # truck, rear part: bumper, the tall tailgate and the big seal across it, painted last
    gate = [disc(-HW - 2, ZR - 95), disc(HW + 2, ZR - 95),         # rear wheels from the side, then the tyres and underside from behind
            panel('mesh', (-HW + 62, GROUND + 12, ZR - 12), (HW - 62, GROUND + 12, ZR - 12), (HW - 62, YU + 4, ZR - 12), (-HW + 62, YU + 4, ZR - 12)),
            panel('tyre', (-HW + 2, GROUND, ZR - 10), (-HW + 62, GROUND, ZR - 10), (-HW + 62, YU + 4, ZR - 10), (-HW + 2, YU + 4, ZR - 10)),
            panel('tyre', (HW - 62, GROUND, ZR - 10), (HW - 2, GROUND, ZR - 10), (HW - 2, YU + 4, ZR - 10), (HW - 62, YU + 4, ZR - 10)),
            panel('bumper', (-HW, YU, ZR + 6), (HW, YU, ZR + 6), (HW, Y0 + 2, ZR + 6), (-HW, Y0 + 2, ZR + 6)),
            panel('tail', (-HW, Y0, ZR), (0, Y0, ZR), (0, YB, ZR), (-HW, YB, ZR), flip=True),
            panel('tail', (0, Y0, ZR), (HW, Y0, ZR), (HW, YB, ZR), (0, YB, ZR)),
            panel('seal', (-82, YU - 2, ZR + 3), (82, YU - 2, ZR + 3), (82, YB - 26, ZR + 3), (-82, YB - 26, ZR + 3))]
    add(MODEL['gate'], 2, model(*build(gate), SCALE))
    # water: an octagon just above the tub's own (now blue) surface, one model per bubbling frame
    for k in (1, 2, 3):
        b = imgs[f'water{k}']; W, H = b.shape[1] * 64, b.shape[0] * 64
        ring = [(math.cos(a), math.sin(a)) for a in (i * math.pi / 4 + math.pi / 8 for i in range(8))]
        v = [(0, wy + 2 + rise(0), 0)] + [(round(168 * TUB_R * c), wy + 2 + rise(round(168 * TUB_R * s)), round(168 * TUB_R * s)) for c, s in ring]
        u = [(W // 2, H // 2)] + [(round(W / 2 + 0.46 * W * c), round(H / 2 + 0.46 * H * s)) for c, s in ring]
        faces = [bytes([0, 1 + (i + 1) % 8, 1 + i, 0, 1 + (i + 1) % 8, 1 + i]) for i in range(8)]
        add(MODEL[f'water{k}'], 2, model(v, u, [(TEX[f'water{k}'], 1, faces)], SCALE))
    # president: torso behind, head sunk onto the shoulders as in the arcade
    pcx = 5; tw, th = round(240 * UNIT), round(60 * UNIT)
    cw, ch = round(73 * UNIT), round(92 * UNIT)            # ...with the profile woman in front of his arm, in the same model
    add(MODEL['body'], 2, model(*quads(('torso_l', pcx - tw // 2, pcx, fy, fy + th, 0), ('torso_r', pcx, pcx + tw // 2, fy, fy + th, 0),
                                       ('woman_c', 60 - cw // 2, 60 + cw // 2, fy, fy + ch, 30)), SCALE, fy))
    nx = pcx + round((119 - 120) * UNIT); hy = fy + th - 24      # the chest's centre line is at x=119 of the 240-wide sprite
    for name, (pw, ph) in (('head1', (39, 57)), ('head2', (41, 55)), ('head3', (35, 47))):
        hw, hh = round(pw * UNIT), round(ph * UNIT); add(MODEL[name], 2, model(*quads((name, nx - hw // 2, nx + hw // 2, hy, hy + hh, 2)), SCALE, fy))
    # the women stand in front of him, close in on either side
    aw, ah = round(103 * UNIT), round(135 * UNIT)
    for name, dx in (('woman_a1', 0), ('woman_a2', 7)):
        add(MODEL[name], 2, model(*quads(('woman_a', -66 + dx - aw // 2, -66 + dx + aw // 2, fy - 6, fy - 6 + ah, 32)), SCALE, fy))
    # dancers: origin at the feet, placed by their objects
    dw, dh = round(96 * SCALE * FIG), round(96 * SCALE * FIG * DH / 44)
    for k in (1, 2, 3): add(MODEL[f'dancer{k}'], 2, model(*quads((f'dancer{k}', -dw // 2, dw // 2, 0, dh, 0))))
    # scene list: the original models plus the new ones
    t_, f_, sz, off = r.E[SCENE]; ids = []
    for k in range(0, sz - 1, 2):
        v = struct.unpack_from('>H', r.d, off + k)[0]
        if v == 0xffff: break
        ids.append(v)
    assert len(ids) == 27
    new = ['water1', 'water2', 'water3', 'body', 'head1', 'head2', 'head3', 'woman_a1', 'woman_a2', 'dancer1', 'dancer2', 'dancer3', 'gate']
    index = {n: len(ids) + i for i, n in enumerate(new)}; ids += [MODEL[n] for n in new]; assert len(ids) <= NBUF
    add(SCENE, 0, struct.pack(f'>{len(ids) + 1}H', *ids, 0xffff) + b'\xff\xff' * (len(ids) % 2 == 0))

    # --- handle array, object table and animation lists in the crash-dump printer's RAM ------------------------------
    dance = [('dancer1', 0.25), ('dancer2', 0.25), ('dancer3', 0.25), ('dancer2', 0.25)]
    def at_(x, z): return ((x << 16) & 0xffffffff, GROUND << 16, (z << 16) & 0xffffffff)
    anims = [('dancer', dance, at_(-215, -215), 0.6), ('dancer', dance, at_(-128, -265), 0.8), ('dancer', dance, at_(235, -340), 0.7),
             ('dancer', dance, at_(160, -275), 1.0),
             ('tub', [(9, 5.0)]),          # the tub itself, so the dancers behind it are painted first (no depth sorting here)
             ('water', [('water1', 0.12), ('water2', 0.12), ('water3', 0.12)]), ('body', [('body', 5.0)]),
             ('head', [('head1', 0.8), ('head3', 0.8), ('head2', 0.8)]),
             ('woman_a', [('woman_a1', 0.5), ('woman_a2', 0.5)]), ('gate', [('gate', 5.0)])]                 # table order = draw order
    nold = (OLD_END - OLD_TABLE) // 0x18; table = CAVE + 4 * NBUF; alist = table + 0x18 * (nold + len(anims))
    blob = bytearray(4 * NBUF) + bytearray(rom[OLD_TABLE - OVB:OLD_END - OVB]); adata = bytearray()
    seen = {}                                                            # identical frame lists are stored once
    for name, frames, *rest in anims:
        pos, phase = rest if rest else (TUB_POS, 1.0); key = tuple(frames)
        if key not in seen:
            seen[key] = len(adata)
            for n, secs in frames: adata += struct.pack('>If', index.get(n, n), secs)
            adata += bytes(8)
        blob += struct.pack('>4If4x', alist + seen[key], *pos, phase)
    blob += adata; end = table + 0x18 * (nold + len(anims))
    o = 0x801049b8 - BOOT; assert struct.unpack_from('>I', rom, o)[0] == 0x27bdff38 and CAVE + len(blob) <= 0x80104cc0
    rom[o:o + 8] = struct.pack('>2I', 0x03e00008, 0); rom[CAVE - BOOT:CAVE - BOOT + len(blob)] = blob
    def put(ram, *pairs):
        for k, (old, new_) in enumerate(pairs):
            a = ram + 4 * k - OVB
            if old is not None: assert struct.unpack_from('>I', rom, a)[0] == old, hex(ram + 4 * k)
            if new_ is not None: struct.pack_into('>I', rom, a, new_)
    hi, lo = CAVE >> 16, CAVE & 0xffff; assert lo < 0x8000 and (end & 0xffff) < 0x8000
    put(0x8002fae8, (0x3c058005, 0x3c050000 | hi), (None, None), (0x24a59110, 0x24a50000 | lo))       # scene load
    put(0x8002fef8, (0x3c058005, 0x3c050000 | hi), (0x24a59110, 0x24a50000 | lo))                     # object create
    put(0x800302ac, (0x3c138005, 0x3c130000 | hi), (0x26739110, 0x26730000 | lo))                     # per-frame draws
    for site in (0x8002fedc, 0x80030620, 0x80030cc8):                                                # the three table loops
        put(site, (0x3c108004, 0x3c100000 | hi), (0x3c118004, 0x3c110000 | hi), (0x26312bac, 0x26310000 | end & 0xffff),
            (0x26102b04, 0x26100000 | table & 0xffff))
    o = 0x80030460 - OVB; assert struct.unpack_from('>I', rom, o)[0] == 0x0c045895; struct.pack_into('>I', rom, o, 0)   # tub is drawn by its object now
    # --- colours and the car -------------------------------------------------------------------------------------------
    for pid in (0x2bb5, 0x2e47, 0x2e48): recolour(rom, r, pid, 0.96, 0.45, 0.55, 0.92)       # wooden tub sides -> the arcade tub's pale pink
    for pid in (0x2bb4, 0x2e49, 0x2e4a, 0x2e4b, 0x2e4c, 0x2e4d): recolour(rom, r, pid, 0.55, 0.75, 0.25, 0.95)   # water -> blue
    o = 0x80030470 - OVB; assert struct.unpack_from('>I', rom, o)[0] == 0x0c04603b; struct.pack_into('>I', rom, o, 0)   # no car
