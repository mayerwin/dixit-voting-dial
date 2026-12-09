# Building the dial from source

Every part is generated from [MartijnR's original parts](../original) by these scripts. The build gives the same STLs, byte for byte, as the ones in [`../stl`](../stl) and inside the print files.

## What you need

- Python 3 with `numpy trimesh manifold3d shapely matplotlib` (`py -3 -m pip install numpy trimesh manifold3d shapely matplotlib`; `scipy` too for `gap_check.py`)
- bash (Git Bash on Windows)
- To slice: Bambu Studio in its default folder
- To render previews: Blender

## Build

```
bash model/build.sh
```

From the repository root, about a minute. It writes `model/out/` (the full-size parts) and one folder per size and nozzle, `model/out_v7_s<size>_n<nozzle>/`, with the STLs and `params.json` (the layer heights the inlays are cut for). It then checks each set with `verify_hidden.py`.

Then slice one size for one nozzle, for example 80 % on the 0.2 nozzle:

```
bash print/v7/slice_v7.sh 080 02            # disc and case, Textured PEI
PLATE=ST bash print/v7/slice_v7.sh 080 02   # Cool Plate SuperTack
CASE_MAT=PLA LOGO_MAT=PETG bash print/v7/slice_v7.sh 080 02 case
bash print/v7/check_gcode.sh <file>         # layers and which filament prints where
```

The print files are written without the model inside (like Bambu Studio's "Export plate sliced file"), so Studio opens them already sliced. The model 3MFs go to `print/v7/src/`, to open and re-slice by hand.

## The scripts

| Script | What it does |
|---|---|
| `dial10.py` | Full-size number disc with 10 digits and 10 click dimples; the cap's window and click bumps moved to match |
| `digits.py`, `layout10.py` | The digits (1 to 7 from the original, 8, 9 and 0 drawn from its 6, in `glyphs_orig.pkl`) and the largest size that fits 10 of them |
| `case_v2.py` | Full-size case: the logo as a flush inlay, the floor relief under the disc, the pin |
| `make_size.py <scale> <nozzle>` | One size for one nozzle: scales everything, then rebuilds in absolute millimetres what must not scale (inlay depths on the layer grid, pin clearance, floor relief), and moves the finger cutout and the window so no other number shows |
| `verify_hidden.py` | Checks on the STLs that no number shows at the finger cutout and only one shows in the window |
| `face_preview.py`, `gap_check.py` | The logo as sliced, drawn from the G-code, and the width of its two narrowest gaps |
| `render.py` | Blender previews, e.g. `OUT=out_v7_s080_n02 S=0.8 N_DISC=disc_body N_NUMS=disc_numbers N_CAP=cap_body N_LOGO=cap_logo blender -b -P model/render.py -- 10` |
| `analyze.py`, `sections.py`, `profile.py`, `fit10.py`, `glyphs.py`, `scale10.py` | Measuring the original parts |
| `font_match.py`, `font_compare.py`, `show_glyphs.py`, `sheet.py` | The search for the original typeface (none matched, hence the drawn 8, 9 and 0) and comparison sheets |

`logo/` holds the redrawn Dixit lettering (version J; G is the one before it), as WKB polygons and SVG.
