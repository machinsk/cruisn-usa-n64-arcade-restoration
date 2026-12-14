# Trophy girl restoration: register the arcade frames onto the N64 frames and rebuild the N64 strips + palette.
import sys, struct, json
import numpy as np
from PIL import Image
sys.path.insert(0, 'tools')
from assets import Rom
from arcpal import load

FRAMES = {0x364: range(0x32e, 0x333), 0x365: range(0x333, 0x338), 0x366: range(0x338, 0x33d),
          0x367: range(0x33d, 0x341), 0x368: range(0x342, 0x346), 0x369: range(0x346, 0x34b)}
PAL_ID = 0x2eb
ARC_PAL = 0x3800

def n64_frame(r, ids):
    """Upright RGBA frame: strips are stored bottom-to-top."""
    ims = [r.image(i) for i in ids][::-1]
    H = sum(im.height for im in ims); out = Image.new('RGBA', (64, H)); y = 0
    for im in ims: out.paste(im, (0, y)); y += im.height
    return out

def arcade_frames(prefix='mame/dump/0110'):
    tex, pal = load(prefix)
    y0 = 7 * 1024 + 660; H = 8 * 1024 + 200 - y0
    a = np.frombuffer(tex[y0 * 256:(y0 + H) * 256], dtype=np.uint8).reshape(H, 256)
    lut = np.array([pal[ARC_PAL + i] + (255,) for i in range(256)], dtype=np.uint8); lut[0] = (0, 0, 0, 0)
    rgba = lut[a]
    out = []
    for (ra, rb) in ((26, 204), (204, 382), (382, 556)):
        band = rgba[ra:rb]
        occ = (band[:, :, 3] > 0).sum(axis=0)
        cut = 90 + int(np.argmin(occ[90:140]))          # gap between the two figures
        for (ca, cb) in ((0, cut), (cut, 256)):
            cell = band[:, ca:cb]
            ys, xs = np.nonzero(cell[:, :, 3]); out.append(Image.fromarray(cell[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 'RGBA'))
    return out

def scaled(im, s):
    """Alpha-aware downscale: premultiply, resize, un-premultiply, hard alpha."""
    w, h = max(1, round(im.width * s)), max(1, round(im.height * s))
    a = np.asarray(im).astype(np.float32); al = a[:, :, 3:4] / 255.0
    pm = Image.fromarray(np.concatenate([a[:, :, :3] * al, a[:, :, 3:4]], axis=2).astype(np.uint8), 'RGBA').resize((w, h), Image.LANCZOS)
    p = np.asarray(pm).astype(np.float32); al2 = p[:, :, 3:4] / 255.0
    rgb = np.where(al2 > 0, p[:, :, :3] / np.maximum(al2, 1e-3), 0).clip(0, 255)
    return np.concatenate([rgb, np.where(al2 >= 0.5, 255, 0)], axis=2).astype(np.uint8)

def register(arc, n64):
    """Best (score, scale, dx, dy) placing the scaled arcade frame on the N64 frame, scored on luminance where both are opaque."""
    N = np.asarray(n64).astype(np.float32); H, W = N.shape[:2]
    nl = N[:, :, :3].mean(axis=2); na = N[:, :, 3] > 0
    best = None
    for s in np.arange(0.50, 0.80, 0.01):
        A = scaled(arc, s).astype(np.float32); h, w = A.shape[:2]
        al = A[:, :, 3] > 0; lum = A[:, :, :3].mean(axis=2)
        for dy in range(-6, H - h + 30):
            for dx in range(-20, W - w + 20):
                x0, y0 = max(dx, 0), max(dy, 0); x1, y1 = min(dx + w, W), min(dy + h, H)
                if x1 - x0 < 30 or y1 - y0 < 60: continue
                sa = al[y0 - dy:y1 - dy, x0 - dx:x1 - dx]; sn = na[y0:y1, x0:x1]
                both = sa & sn; nb = both.sum()
                if nb < 1500: continue
                d = np.abs(lum[y0 - dy:y1 - dy, x0 - dx:x1 - dx] - nl[y0:y1, x0:x1])[both].mean()
                mism = (sa ^ sn).sum() / nb                       # silhouette disagreement
                sc = d + 60 * mism
                if best is None or sc < best[0]: best = (float(sc), float(s), dx, dy)
    return best
