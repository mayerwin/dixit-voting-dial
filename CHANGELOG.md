# Changelog

The versions of the design, newest first. The print files and STLs here are v7.

## v7 (2026-11-25)

- The window and the numbers move towards the centre: 0.56, 0.59 and 0.67 mm at 70, 80 and 100 %. At the top of the window, the low point of the disc's wavy edge could show as a small dark spot when seen at an angle.
- Faster files for the 0.2 nozzle: the disc's white and the case colour print at 2 mm³/s instead of Bambu's 1 mm³/s. The numbers and letters keep their own speed, and the lines next to them are capped so none goes faster than before. 80 % case: 2 h 50 down to 1 h 59. Not yet checked on a print: the hidden fill printed at 2 mm³/s (the back of the case, the underside of the disc).
- A v7 disc needs a v7 case. For a disc printed from v6, `VER=v6.4 bash model/build.sh` builds a case with the new window that fits it.

## v6 (2026-11-23 and 24)

- The cap's logo is the redrawn Dixit lettering, version J, with its two narrowest gaps opened for the 0.2 nozzle.
- Print-ready files and the chooser (`Choose and open in Bambu Studio.bat`), which checks a file before opening it.
- Files for Cool Plate SuperTack, and cases in PLA with PETG letters or the reverse.
- The bed face's outer edges are chamfered (0.2 mm on layer 1, 0.1 on layer 2) so the first layers don't peel.
- One wall around the letters instead of four: no ring of a different line direction around the logo, and no see-through void where strokes cross.
- On the 0.2 nozzle, the first layer prints slower (15 and 20 mm/s) with 0.3 mm lines and 5 % more flow, so thin strokes grip the plate.

## v5 (2026-11-23)

- A first redrawn lettering (version G). Not released.

## v4 (2026-11-22)

- The finger cutout is narrower, on the cap and the base, so the number opposite the window stays 0.5 mm under the cap: before, up to 0.8 mm of it showed at full size.
- Three sizes (100, 80 and 70 %), each built for the 0.2 and the 0.4 nozzle, with every inlay a whole number of layers.

## v3 (2026-11-16)

- The logo inlay is 0.8 mm deep at full size: at 0.4 mm the black showed through the white.

## v2 (2026-11-16)

- The logo becomes a flush inlay instead of a deboss, so the first layer has no loose islands.
- The disc rests on a ring under the click bumps instead of the whole floor, so it turns more easily with the same click. The pin goes from 6.72 to 6.5 mm.

## v1 (2026-11-15)

- 10 numbers at 36°: digits 10.2 mm high ("10" 9.3 mm) on a 24.6 mm radius, a 15.3 mm window. 10 click dimples on an 11 mm radius, and the cap's bumps at 108° from the window.
