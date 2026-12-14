# Conservative search for asset ids nothing reaches: models in no terminated scene list whose id never appears as an
# aligned u16/u32 in the code+data segments (ROM 0x1000-0x80590), then textures/palettes used only by those models.
import sys, struct, collections
sys.path.insert(0, 'tools')
from assets import Rom
from models import groups
def find(path="roms/n64/Cruis'n USA (USA).z64"):
    r = Rom(path); d = r.d
    inscene = set()
    for i, (t, f, sz, off) in enumerate(r.E):
        if t == 0 and sz < 20000:
            for k in range(0, sz - 1, 2):
                v = struct.unpack_from('>H', d, off + k)[0]
                if v == 0xffff: break
                inscene.add(v)
    code16 = set(struct.unpack_from(f'>{(0x80590 - 0x1000) // 2}H', d, 0x1000))
    users = collections.defaultdict(set); unparsed = False
    orphan_models = []
    for i, (t, f, sz, off) in enumerate(r.E):
        if t in (1, 2):
            g = groups(r, i)
            if g is None: continue
            for tex, n, fl, o in g: users[tex].add(i)
            if i not in inscene and i not in code16: orphan_models.append(i)
    om = set(orphan_models)
    tex = [t for t, u in users.items() if u <= om and t not in code16]
    paluse = collections.defaultdict(set)
    for i, (t, f, sz, off) in enumerate(r.E):
        if t == 4 and sz > 8: paluse[struct.unpack_from('>H', d, off + 6)[0]].add(i)
    ts = set(tex); pal = [p for p, u in paluse.items() if u <= ts and p not in code16]
    return r, sorted(om), sorted(tex), sorted(pal)
if __name__ == '__main__':
    r, m, t, p = find(); print(len(m), 'models', len(t), 'textures', len(p), 'palettes')
    print('models', [hex(x) for x in m][:80]); print('textures', [hex(x) for x in t][:80]); print('palettes', [hex(x) for x in p])
