# bambu-slice

Slices from the command line with Bambu Studio (installed in its default folder), using its own system profiles. `print/v7/slice_v7.sh` calls it.

| Script | What it does |
|---|---|
| `slice.py` | Slices a 3MF with a machine, process, filament and plate preset, plus `--set` / `--fset` overrides, and writes a `.gcode.3mf` that opens in Bambu Studio ready to print. `--min-save` leaves the model out, like Studio's "Export plate sliced file" |
| `multipart_3mf.py` | Builds a 3MF whose objects are made of several STL parts, each on its own filament (a white body with black inlaid numbers), with optional modifiers that carry their own settings |
| `flatten_profile.py` | Resolves a system preset's inheritance into the full settings Bambu Studio's command line expects |
