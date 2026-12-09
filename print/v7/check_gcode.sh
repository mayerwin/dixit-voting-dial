#!/usr/bin/env bash
# Summarise a sliced .gcode.3mf: settings, layers, and at which heights each filament prints.
f="$1"
unzip -p "$f" Metadata/project_settings.config | py -3 -c "
import json,sys;d=json.load(sys.stdin)
print({k:(d[k][0] if isinstance(d[k],list) else d[k]) for k in ['layer_height','initial_layer_print_height','outer_wall_speed','outer_wall_acceleration','top_surface_speed','wall_generator','elefant_foot_compensation','initial_layer_speed']}, 'map', d.get('filament_map'), 'colours', d['filament_colour'])"
unzip -p "$f" Metadata/plate_1.gcode | awk '
  /^; Z_HEIGHT:/ {z=$3; n++}
  /^; FEATURE:/ {feat=$3}
  /^T[0-9]+/ {t=$1}
  /^G1 .*E[0-9.]+/ && /X|Y/ && feat!="Prime" && feat!="Wipe" {if (!(z SUBSEP t in seen)) {seen[z,t]=1; zs[t]=zs[t] " " z}}
  END {print "layers", n, "last Z", z; for (k in zs) {m=split(zs[k],a," "); printf "%s: %d layers, first %s last %s\n", k, m, a[1], a[m]}}'
