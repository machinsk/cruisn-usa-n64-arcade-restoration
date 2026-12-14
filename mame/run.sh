#!/bin/bash
# usage: TAG=x EVENTS=... STOP_AT=.. ./run.sh   -> snapshots in snap/$TAG, contact sheet snap/$TAG.png
cd "$(dirname "$0")"; rm -rf "snap/$TAG"; mkdir -p "snap/$TAG"
mame crusnusa41 -rompath roms -video none -sound none -nothrottle -skip_gameinfo -nvram_directory nvram_ro_$TAG -snapshot_directory "snap/$TAG" -autoboot_script play.lua 2>&1 | grep -E "dumped|rror|atal"
../.venv/bin/python -I - "$TAG" <<'PY'
import sys,glob
from PIL import Image
tag=sys.argv[1]; fs=sorted(glob.glob(f'snap/{tag}/crusnusa41/*.png'))
ims=[Image.open(f).convert('RGB').crop((0,0,512,400)).resize((256,200)) for f in fs]
W=6; sh=Image.new('RGB',(W*258,((len(ims)+W-1)//W)*202))
for i,im in enumerate(ims): sh.paste(im,((i%W)*258,(i//W)*202))
sh.save(f'snap/{tag}.png'); print(len(ims),'snaps',sh.size)
PY
