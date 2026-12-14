#!/bin/bash
# usage: emu/run.sh <rom> <script> ; makes emu/sheet.png from the shots taken
cd "$(dirname "$0")/.." && mkdir -p emu/old && mv emu/shots/*.png emu/old/ 2>/dev/null
.venv/bin/python -I tools/m64.py "$1" "$2" 2>&1 | grep -v "^core: .*Warning"
.venv/bin/python -I -c "
import glob
from PIL import Image
f=sorted(glob.glob('emu/shots/*.png')); n=len(f); c=min(n,6); r=(n+c-1)//c
s=Image.new('RGB',(320*c,240*r))
for i,p in enumerate(f): s.paste(Image.open(p).convert('RGB').resize((320,240)),(320*(i%c),240*(i//c)))
s.save('emu/sheet.png'); print(n,'shots')"
