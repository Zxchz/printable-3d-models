# Slicing and failures

Contents: using slice_check.py · settings worth changing · failure causes · limits of the checks

## slice_check.py

- Find names with `--list "X2D"`, or for other makers `--vendor Creality --list "Ender-3"`. Vendors in the download: BBL, Prusa, Creality, Anycubic, Elegoo, Anker, Qidi, Voron and a few more. If their exact model is missing, use the nearest one with the same nozzle and bed, and say so.
- It prints the settings the slicer really used. Read that line. Called directly from the command line, Bambu Studio ignores inherited profile values, uses built-in defaults and still reports success. The script merges the profiles first, so don't bypass it.
- Change settings with `--set wall_loops=4`. Tell the person each one that differs from the stock profile.
- `--picture` with `--at` heights shows the plastic (walls blue, fill grey, bridges and overhangs red) against the model's outline (black). Look at layer 1, layer 2, and through each small feature.
- `--keep DIR` saves the sliced 3MF. It is for inspection. Nobody has confirmed how it opens in Bambu Studio's window, so send the plain STL or 3MF as the print file.

| Finding | Usual answer |
|---|---|
| detail not printed, top missing | Thicker than one line, or a finer nozzle |
| hole or gap filled in | Widen it to 0.3 mm or more |
| first layer loses detail | Start the feature above layer 1, lead in at 45°, or `--set elefant_foot_compensation=0` |
| printed in mid-air | Turn, split, or support it |
| wall over nothing | A bridge edge or steep curve. Fine if hidden and short, otherwise chamfer it |
| slicer refused | Read its message. Often an object outside the plate, a floating part, or a filament that doesn't suit the `--plate` |

## Settings worth changing

- Strength: `wall_loops` 4 to 6 before more infill.
- Clean fits and small pockets: a High Quality profile, or slower outer walls.
- Small base or tall part: a brim.
- Curved tops: thinner layers.
- PETG: dry filament, clean plate, slower first layer.
- Leave the rest at the maker's profile. Each change is one more thing the person has to copy correctly.

## Failure causes

Ask for a photo of the failed area and of the first layer. Then look at the same height in the slice.

| They see | Check first |
|---|---|
| Fit too tight or too loose | One caliper reading of the printed hole and of the part. Correct by that difference, once |
| Small ribs or bumps missing or loose | First-layer trim, feature under two lines wide |
| Came off the plate | Contact area, dirty plate, no brim |
| Corners lifting | Sharp corners, big solid area, draughts, ABS without an enclosure |
| Drooping underside | Overhang or bridge length in `check_print.py` |
| Snapped cleanly along a layer | Load across the layers. Turn the part, don't just thicken it |
| Print-in-place joint fused | Gap, first-layer squash inside the joint |
| Hairs and blobs | Damp filament, not the model |
| Rattles or clacks | Gaps between moving or loose pieces |
| Magnets jump out | Seat open in the direction of the pull while loading |

Say which cause the evidence supports, and how sure you are. If it is the design, say that.

## What the checks can't see

- True printed size on their machine, layer bonding, warping, damp filament, dirty plate
- Feel, sound, wear and long-term creep
- Several loose parts acting on each other, magnet forces, flexible parts bending
- Whether the design does what the person wanted

`check_print.py` uses fixed angles and widths, so it can warn about something that prints fine, or pass something fussy. The slice is the better witness for small details, and a test piece beats both.
