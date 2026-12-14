#!/bin/bash
# One race per wheel position: dump textures mid-race and snapshot the chosen track.
cd "$(dirname "$0")"
C="20:coin:1;20.3:coin:0;21:coin:1;21.3:coin:0;22:coin:1;22.3:coin:0;23:coin:1;23.3:coin:0;25:start:1;25.3:start:0"
one(){ v=$1; rm -rf "nvram_ro_w$v" "snap/w$v"; cp -r nvram "nvram_ro_w$v"; mkdir -p "snap/w$v"
  TAG=w$v EVENTS="$C;26.5:wheel:$v;35:gas:255;35.4:gas:0;36:wheel:128;40:gas:255;40.4:gas:0;45:gas:255;45.4:gas:0;58:gas:255" SNAP_FROM=34.5 SNAP_EVERY=40 DUMP_AT=78 STOP_AT=80 \
  mame crusnusa41 -rompath roms -video none -sound none -nothrottle -skip_gameinfo -nvram_directory "nvram_ro_w$v" -snapshot_directory "snap/w$v" -autoboot_script play.lua >/dev/null 2>&1; }
for batch in "16 32 48 64 80" "96 112 128 144 160" "176 192 208 224 240"; do for v in $batch; do one $v & done; wait; done
