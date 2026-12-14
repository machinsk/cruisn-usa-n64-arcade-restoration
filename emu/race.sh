#!/bin/bash
# emu/race.sh <rom> [extra script]  - boot, pick the default track/car, hold gas, shot+peek every 300 frames
PRE="600:tap:start;800:tap:start;1000:tap:start;1200:tap:start;1400:tap:a;1600:tap:a;1800:tap:a;2000:tap:a"
P=""; for f in $(seq ${FROM:-2100} ${STEP:-300} ${TO:-6000}); do P="$P;${f}:shot;${f}:peek:80067938:8"; done
M64_STALLPEEK=80067938,80066da8 "$(dirname "$0")/run.sh" "$1" "$PRE$P;$2" 2>&1 | grep -v Traceback
