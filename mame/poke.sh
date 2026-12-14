#!/bin/bash
# Start a race on Arizona but force the track number to $1 while the game loads; snapshots + dump.
cd "$(dirname "$0")"
C="20:coin:1;20.3:coin:0;21:coin:1;21.3:coin:0;22:coin:1;22.3:coin:0;23:coin:1;23.3:coin:0;25:start:1;25.3:start:0"
one(){ v=$1; rm -rf "nvram_ro_p$v" "snap/p$v"; cp -r nvram "nvram_ro_p$v"; mkdir -p "snap/p$v"
  TAG=p$v POKE="35.6:52:$v" EVENTS="$C;26.5:wheel:16;35:gas:255;35.4:gas:0;36:wheel:128;40:gas:255;40.4:gas:0;45:gas:255;45.4:gas:0;58:gas:255" SNAP_FROM=52 SNAP_EVERY=9 DUMP_AT=78 STOP_AT=82 \
  mame crusnusa41 -rompath roms -video none -sound none -nothrottle -skip_gameinfo -nvram_directory "nvram_ro_p$v" -snapshot_directory "snap/p$v" -autoboot_script play.lua >/dev/null 2>&1; }
for v in "$@"; do one $v & done; wait
