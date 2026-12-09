#!/usr/bin/env bash
# Slice one v7 set: the disc (numbers hidden at the finger cutout, layer-exact inlays; same as v4's) and the
# case (cap + base) with the redrawn Dixit logo, version J.
# Run from the repository root after `cd model; py -3 make_size.py <scale> <nozzle>` (or `bash model/build.sh`).
# Usage: bash print/v7/slice_v7.sh 080 02 [disc|case]   (scale in %, nozzle 02|04; both parts if omitted)
# PLATE=PEI (default) or ST (Cool Plate SuperTack; files end _ST). P=<dir> writes elsewhere (default print/v7). Check a result with: bash print/v7/check_gcode.sh <file>
# CASE_MAT / LOGO_MAT = PETG (default) or PLA: the case body and its letters, e.g.
#   CASE_MAT=PLA LOGO_MAT=PETG bash print/v7/slice_v7.sh 080 02 case
# When they differ, the file carries Bambu's PLA + PETG rules (wiki h2d-pla-and-petg-mutual-support, read
# 2026-11-23): Textured PEI bed 60 C for both filaments (Studio otherwise takes the hotter one, 70) and PLA at
# 230 C on every layer. No door rule: the H2C's start G-code turns on its PLA chamber auto-cooling by itself
# (M142 "PLA/TPU chamber autocooling" whenever a PLA is in the print). The disc stays PETG.
# Output: PRINT-READY files (--min-save, no model inside, like Studio's "Export plate sliced file"). Bambu Studio
# opens them in Preview, already sliced: Slice plate is greyed out, Sync cannot swap presets, and "Print plate"
# sends exactly this G-code (temperatures included). Checked in the GUI on 2026-11-24. To edit or re-slice by
# hand, open the model 3MF in src/ instead.
set -euo pipefail
PCT=$1; NZ=$2; WHAT=${3:-both}
CM=${CASE_MAT:-PETG}; LM=${LOGO_MAT:-PETG}
T=tools/bambu-slice
M=model/out_${MVER:-v7}_s${PCT}_n${NZ}   # v7 (2026-11-25): window AND numbers 0.56-0.67 mm in (v6 discs do not fit v7 cases)
P=${P:-print/v7}
DL=$(py -3 -c "import json;print(json.load(open('$M/params.json'))['disc_layer'])")
L() { local n=$1 v=$2 s=$2; for ((i=1;i<n;i++)); do s="$s,$v"; done; echo "$s"; }
FIL() { echo "Generic $1 @BBL H2C ${NZ:0:1}.${NZ:1} nozzle"; }
# 0.2 nozzle flow (2026-11-25: 2 mm3/s, without changing anything that could worsen the text).
# Bambu's 0.2 profiles cap the flow at 1 mm3/s for PETG and 1.6 for PLA, so the solid case and disc ran at about
# 50 mm/s whatever the speed settings. The BODY filament (case colour, disc white) goes to 2 mm3/s: 80 % case
# 2 h 50 -> about 1 h 55. The TEXT filament (white letters, black numbers) keeps Bambu's value: its paths and
# speeds are unchanged. Next to the text (case: the 2 mm logo_zone band on the logo layers; disc: the number
# layers and the one under them) every body speed is capped at what the old limit allowed a 0.36 mm wide line
# (OLDMVS / 0.034 mm2), so no line there extrudes faster than the old maximum (checked on the G-code: 80 %,
# white letters and black numbers move for move identical, body flow next to the text under the old maximum).
OLDMVS() { case $1 in PLA) echo 1.6 ;; *) echo 1 ;; esac; }
CAPSPD() { local v k o=""; v=$(py -3 -c "print(int($(OLDMVS $1) / 0.034))")
  for k in outer_wall_speed inner_wall_speed internal_solid_infill_speed top_surface_speed gap_infill_speed sparse_infill_speed bridge_speed; do
    o="$o;$k=$(L $N $v)"; done; echo "${o#;}"; }
BODYMVS() { if [ "$NZ" = 02 ]; then echo "--fset 1:filament_max_volumetric_speed=2,2"; fi; }
if [ "$NZ" = "02" ]; then
  N=4
  # 0.10 Standard with the 0.4 "High Quality" pacing: outer walls 50 mm/s at 2000 mm/s2, top surfaces 100
  COMMON=(--machine "Bambu Lab H2C 0.2 nozzle" --process "0.10mm Standard @BBL H2C 0.2 nozzle"
          --set outer_wall_speed=$(L $N 50) --set outer_wall_acceleration=$(L $N 2000)
          --set default_acceleration=$(L $N 4000) --set top_surface_speed=$(L $N 100))
  # first layer (the visible face) slow and a little wide and full, so thin letter strokes grip the plate
  # (2026-11-24: the D's first-layer fill came loose at 25/40 mm/s, 0.25 mm lines, on Textured PEI)
  FL=(--set initial_layer_speed=$(L $N 15) --set initial_layer_infill_speed=$(L $N 20)
      --set initial_layer_line_width=0.3 --set initial_layer_flow_ratio=1.05)
else
  N=5
  COMMON=(--machine "Bambu Lab H2C 0.4 nozzle" --process "0.12mm High Quality @BBL H2C")
  FL=(--set initial_layer_speed=$(L $N 30) --set initial_layer_infill_speed=$(L $N 50))
fi
# PLATE=PEI (default, Textured PEI, matte textured face) or ST (Bambu Cool Plate SuperTack, smooth face)
PL=${PLATE:-PEI}
case $PL in PEI) PLN="Textured PEI Plate"; BK=textured_plate_temp ;; ST) PLN="Supertack Plate"; BK=supertack_plate_temp ;;
  *) echo "PLATE must be PEI or ST" >&2; exit 1 ;; esac
COMMON+=(--plate "$PLN" --set wall_generator=arachne
         --set elefant_foot_compensation=0 --set wipe_tower_x=260,260 --set wipe_tower_y=260,260)
for kv in ${EXTRA:-}; do COMMON+=(--set "$kv"); done   # EXTRA="key=value ...": more process settings (tests)
NAME=dixit-dial10-v7-s${PCT}
mkdir -p $P/src
if [ "$WHAT" != case ]; then
  # disc sliced at the layer height that puts its top exactly on a layer (params.json disc_layer)
  ZONE=()
  if [ "$NZ" = 02 ]; then   # zone: the number layers + 1 under them, whole disc. Extruder 0 = keep each part's own (1 paints the numbers white)
    py -3 -c "import sys,json,trimesh; p=json.load(open(sys.argv[1])); t=2.9*p['scale']; z0=t-p['num_depth']-p['disc_layer']-0.01; m=trimesh.creation.cylinder(radius=60, height=t+1-z0, sections=64); m.apply_translation((0,0,(z0+t+1)/2)); m.export(sys.argv[2])" "$M/params.json" "$P/src/${NAME}_n${NZ}_numzone.stl"
    ZONE=("$P/src/${NAME}_n${NZ}_numzone.stl:0:modifier:$(CAPSPD PETG)")
  fi
  py -3 $T/multipart_3mf.py --out $P/src/${NAME}_n${NZ}_disc.3mf --object disc_s${PCT} $M/disc_body.stl:1 $M/disc_numbers.stl:2 ${ZONE[@]+"${ZONE[@]}"} >/dev/null
  py -3 $T/slice.py --min-save "${COMMON[@]}" --filament "$(FIL PETG)" --filament "$(FIL PETG)" $(BODYMVS) --set layer_height=$DL \
    --fset "1:filament_colour=#FFFFFF" --fset "2:filament_colour=#161616" \
    "${FL[@]}" --out "$P/${NAME}_disc_PETG-white-black_H2C-${NZ:0:1}.${NZ:1}_${PL}.gcode.3mf" $P/src/${NAME}_n${NZ}_disc.3mf 2>&1 | grep -E "result|plate 1|estimated" || true
fi
if [ "$WHAT" != disc ]; then
  MIX=(); CNAME=case_${CM}-black-white-logo
  if [ "$CM" != "$LM" ]; then
    CNAME=case_${CM}-black_${LM}-white-logo
    for i in 1 2; do
      m=$CM; [ $i = 2 ] && m=$LM
      MIX+=(--fset "$i:$BK=60" --fset "$i:${BK}_initial_layer=60")
      if [ "$m" = PLA ]; then MIX+=(--fset "$i:nozzle_temperature=230,230" --fset "$i:nozzle_temperature_initial_layer=230,230"); fi
    done
  fi
  # letters: ONE wall, the rest solid fill whose direction turns every layer. With 4 walls the same tiny corner
  # voids (e.g. where the X strokes cross) repeated on all 6 letter layers and showed the case colour through
  # (print of 2026-11-24). 1 wall: no see-through void left (70 %, measured on the G-code). LOGO_OPTS overrides.
  py -3 $T/multipart_3mf.py --out $P/src/${NAME}_n${NZ}_case.3mf --object cap_s${PCT} $M/cap_body.stl:1 $M/cap_logo.stl:2:part:${LOGO_OPTS-wall_loops=1} "$M/logo_zone.stl:1:modifier:wall_loops=${LOGO_WALLS:-1}$(if [ "$NZ" = 02 ]; then echo ";$(CAPSPD $CM)"; fi)" --object base_s${PCT} $M/base.stl:1 >/dev/null
  # infill_wall_overlap 40 % (default 15): closes the dotted ring of first-layer gaps between the walls around
  # the letters and the bottom surface, which showed as a dark outline around the logo (print of 2026-11-24)
  py -3 $T/slice.py --min-save "${COMMON[@]}" "${FL[@]}" --set infill_wall_overlap=40% --filament "$(FIL $CM)" --filament "$(FIL $LM)" ${MIX[@]+"${MIX[@]}"} $(BODYMVS) \
    --fset "1:filament_colour=#161616" --fset "2:filament_colour=#FFFFFF" \
    --out "$P/${NAME}_${CNAME}_H2C-${NZ:0:1}.${NZ:1}_${PL}.gcode.3mf" $P/src/${NAME}_n${NZ}_case.3mf 2>&1 | grep -E "result|plate 1|estimated" || true
fi
