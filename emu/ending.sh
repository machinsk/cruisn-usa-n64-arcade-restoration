#!/bin/bash
# emu/ending.sh [rom]  - Cruise the USA, let the race time out, go to the celebration scene; shots f5500..6200
cd "$(dirname "$0")/.."
PRE="600:tap:start;800:tap:start;1000:tap:start;1200:tap:start;1400:tap:a;1600:tap:a;1800:tap:a;2000:tap:a"
S="$PRE;5000:tap:start;5400:tap:start"; for f in $(seq ${FROM:-5500} ${STEP:-60} ${TO:-6200}); do S="$S;${f}:shot"; done
emu/run.sh "${1:-emu/ending_test.z64}" "$S" | tail -4
