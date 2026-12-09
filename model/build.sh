#!/usr/bin/env bash
# Builds every part of the current version (v7) from the original parts in ../original/stl, then checks them.
# Usage (Git Bash on Windows, or any bash with Python 3): bash model/build.sh        about a minute
#   PY="python3" bash model/build.sh     where Python is not started with "py -3"
# Output: model/out/ (full size, intermediate) and model/out_v7_s<pct>_n<nozzle>/ (STLs + params.json), as in ../stl/.
# VER=v6.4 bash model/build.sh builds the earlier v6 case instead (only the window moves; it fits a v6 disc).
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-py -3}
VER=${VER:-v7}
# full size: the 10-number disc (the chosen layout: digit scale 0.715, "10" at 90 % size and 92 % width, no gap
# inside "10", numbers on a 24.6 mm radius), then the case (logo inlay, floor relief, pin)
K=0.715 TEN_GAP=0 TEN_SX=0.92 TEN_S=0.9 R_NUM=24.6 $PY dial10.py
$PY case_v2.py
for s in "0.70 0.2" "0.80 0.2" "0.80 0.4" "1.0 0.2" "1.0 0.4"; do
  set -- $s
  VER=$VER $PY make_size.py $1 $2
  d=out_${VER}_s$(printf %03d $(awk "BEGIN{print int($1*100+0.5)}"))_n${2/./}
  $PY verify_hidden.py $d cap_body disc_numbers $1
done
