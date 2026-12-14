# Build every restoration part, in order, into one ROM; writes an IPS per step and a combined IPS.
import sys, hashlib, importlib
sys.path.insert(0, 'tools')
from assets import Rom
from n64crc import fix
PARTS = [('01-trophy-girl', 'part_trophy'), ('02-roadkill', 'part_roadkill'), ('03-gore-debris', 'part_gore'), ('04-deer', 'part_deer'), ('05-hot-tub-ending', 'part_ending')]
SRC = "roms/n64/Cruis'n USA (USA).z64"
CLEAN_SHA1 = 'aefe77a5518fe74519908b6cbc97cb81b8570897'

def write_ips(clean, rom, path):
    changed = [i for i in range(len(rom)) if rom[i] != clean[i]]
    recs = []; i = 0
    while i < len(changed):
        j = i
        while j + 1 < len(changed) and changed[j + 1] - changed[j] <= 8 and changed[j + 1] - changed[i] < 0xff00: j += 1
        a, b = changed[i], changed[j] + 1
        assert a != 0x454f46, 'record offset collides with the IPS end marker'
        recs.append(a.to_bytes(3, 'big') + (b - a).to_bytes(2, 'big') + bytes(rom[a:b])); i = j + 1
    open(path, 'wb').write(b'PATCH' + b''.join(recs) + b'EOF')
    return len(changed), (hex(changed[0]), hex(changed[-1])) if changed else None

r = Rom(SRC); clean = r.d
assert hashlib.sha1(clean).hexdigest() == CLEAN_SHA1, 'source ROM is not the clean US v1.0 dump'
# Parts build on each other: each part's IPS applies on top of the previous ones (apply them in order), and the
# combined IPS takes a clean ROM straight to the finished one.
rom = bytearray(clean)
for name, mod in PARTS:
    prev = bytes(rom); importlib.import_module(mod).apply(rom, r)
    if any(rom[i] != clean[i] for i in range(0x40, 0x101000)): fix(rom)        # the boot checksum covers the first megabyte
    n, rng = write_ips(prev, rom, f'patch/{name}.ips'); print(f'{name}: {n} bytes changed {rng}')
n, rng = write_ips(clean, rom, 'patch/cruisn-usa-arcade-restoration.ips')
open("patch/Cruis'n USA (USA) [arcade restoration].z64", 'wb').write(rom)
print(f'combined: {n} bytes changed, sha1 {hashlib.sha1(rom).hexdigest()}')
