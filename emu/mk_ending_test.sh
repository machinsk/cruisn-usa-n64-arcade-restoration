#!/bin/bash
# rebuild all parts, then emu/ending_test.z64 = combined ROM that goes to the ending after any Cruise the USA race
cd "$(dirname "$0")/.." && .venv/bin/python -I tools/build_all.py | tail -2 && .venv/bin/python -I - <<'PY'
import sys,struct
sys.path.insert(0,'tools')
from n64crc import fix
d=bytearray(open("patch/Cruis'n USA (USA) [arcade restoration].z64",'rb').read()); OB=0x7ffc7150
for a,old,new in ((0x80027318,0x07200012,0),(0x80027324,0x2901000e,0x29010000)):
    assert struct.unpack_from('>I',d,a-OB)[0]==old; struct.pack_into('>I',d,a-OB,new)
fix(d); open('emu/ending_test.z64','wb').write(d)
PY
