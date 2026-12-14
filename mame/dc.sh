#!/bin/bash
# Washington DC race with gas held. Env: TAG, POKES, DUMP_AT, STOP_AT, SNAP_FROM, SNAP_EVERY, RAM_ONLY, EXTRA (more events)
cd "$(dirname "$0")"
C="20:coin:1;20.3:coin:0;21:coin:1;21.3:coin:0;22:coin:1;22.3:coin:0;23:coin:1;23.3:coin:0;25:start:1;25.3:start:0"
rm -rf "nvram_ro_$TAG" "snap/$TAG"; cp -r nvram "nvram_ro_$TAG"; mkdir -p "snap/$TAG"
POKE="30:60:13" EVENTS="$C;26.5:wheel:${WHEEL:-16};35:gas:255;35.4:gas:0;36:wheel:128;40:gas:255;40.4:gas:0;45:gas:255;45.4:gas:0;58:gas:255;$EXTRA" \
mame crusnusa41 -rompath roms -video none -sound none -nothrottle -skip_gameinfo -nvram_directory "nvram_ro_$TAG" -snapshot_directory "snap/$TAG" -autoboot_script play.lua 2>&1 | grep -E "dumped|atal"
../.venv/bin/python -I - "$TAG" <<'PY'
import sys,glob
from PIL import Image
tag=sys.argv[1]; fs=sorted(glob.glob(f'snap/{tag}/crusnusa41/*.png'))
if fs:
    W=6; sh=Image.new('RGB',(W*258,((len(fs)+W-1)//W)*202))
    for i,f in enumerate(fs): sh.paste(Image.open(f).convert('RGB').crop((0,0,512,400)).resize((256,200)),((i%W)*258,(i//W)*202))
    sh.save(f'snap/{tag}.png'); print(len(fs),'snaps')
PY
