# Part 01 - trophy girl: arcade art (upper body) over the N64 frames, one shared 256-colour palette, strips rewritten in place.
import sys, json, struct, hashlib
import numpy as np
from PIL import Image
sys.path.insert(0, 'tools')
from trophy import *


def apply(rom, r):
    arc = arcade_frames(); reg = json.load(open('out/trophy_reg.json'))
    frames = []
    for k, ids in enumerate(FRAMES.values()):
        n = np.asarray(n64_frame(r, ids)).copy(); H = n.shape[0]
        _, s, dx, dy = reg[k]; A = scaled(arc[k], s); h, w = A.shape[:2]
        out = n.copy()
        bottom = min(dy + h, H)
        out[:bottom] = 0                                   # above the arcade frame's lower edge: arcade pixels only
        y0, x0 = max(dy, 0), max(dx, 0); y1, x1 = bottom, min(dx + w, 64)
        out[y0:y1, x0:x1] = A[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
        # close any gap at the seam: where the arcade row is transparent but the N64 leg row just below is opaque, keep the N64 pixel
        seam = slice(max(bottom - 3, 0), bottom)
        keep = (out[seam, :, 3] == 0) & (n[seam, :, 3] > 0) & (np.arange(64)[None, :] > 8)
        out[seam][keep] = n[seam][keep]
        frames.append(out)

    # shared palette: index 0 transparent, 255 colours from all opaque pixels
    opaque = np.concatenate([f[f[:, :, 3] > 0][:, :3] for f in frames])
    strip = Image.fromarray(opaque.reshape(1, -1, 3), 'RGB')
    q = strip.quantize(colors=255, method=Image.MEDIANCUT, dither=Image.NONE)
    pal = np.array(q.getpalette()[:255 * 3], dtype=np.int32).reshape(-1, 3)
    pal5 = np.clip(np.round(pal / 255 * 31), 0, 31).astype(np.int32)          # N64 colours are 5 bits per channel
    pal8 = pal5 * 255 // 31
    def to_index(f):
        px = f[:, :, :3].astype(np.int32).reshape(-1, 1, 3)
        idx = ((px - pal8[None, :, :]) ** 2).sum(axis=2).argmin(axis=1) + 1
        idx[f[:, :, 3].reshape(-1) == 0] = 0
        return idx.reshape(f.shape[:2]).astype(np.uint8)

    # write palette (keep its 8-byte header)
    t, fl, sz, off = r.E[PAL_ID]; assert t == 3 and sz == 520
    words = [0] + [int((c[0] << 11) | (c[1] << 6) | (c[2] << 1) | 1) for c in pal5]
    words += [0] * (256 - len(words))
    rom[off + 8:off + 520] = struct.pack('>256H', *words)
    # write strips (stored bottom-to-top, header untouched)
    for f, ids in zip(frames, FRAMES.values()):
        idx = to_index(f); y = idx.shape[0]
        for i in ids:
            tx = r.tex(i); assert tx['w'] == 64 and tx['pal'] == PAL_ID
            y -= tx['h']; assert y >= 0
            rom[tx['off'] + 8:tx['off'] + 8 + 64 * tx['h']] = idx[y:y + tx['h']].tobytes()
        assert y == 0
