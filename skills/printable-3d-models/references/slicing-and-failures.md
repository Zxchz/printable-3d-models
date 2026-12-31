# Slicing and failures

Contents: using slice_check.py · virtual_print.py · settings worth changing · failure causes · limits of the checks

## slice_check.py

- Find names with `--list "X2D"`, or for other makers `--vendor Creality --list "Ender-3"`. Vendors in the download: BBL, Prusa, Creality, Anycubic, Elegoo, Anker, Qidi, Voron and a few more. If their exact model is missing, use the nearest one with the same nozzle and bed, and say so.
- "Success" from a slicer only means that it ran. Called directly from the command line, Bambu Studio ignores inherited profile values, uses built-in defaults and still reports success. So the script merges the profiles first, then compares about 300 settings with the ones written in the G-code, and the plastic with your model. Don't bypass it. If you use another slicer or converter, check its output the same way, not its exit code.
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
| setting ignored | The print would differ from what you planned. Find the right setting name with `--list`, or change the profile |
| slicer refused | Read its message. Often an object outside the plate, a floating part, or a filament that doesn't suit the `--plate` |

## virtual_print.py

It stacks the slicer's own lines back into two solids, `part.fat.stl` and `part.thin.stl`. Look at them with `render.py` when a finding is unclear.

| Finding | Usual answer |
|---|---|
| fuses together | Open the gap to 0.3 mm a side, two or more layers up and down |
| falls apart | The link is too thin for the slicer, or the drawn parts only touch |
| binds on a fat print (from `check_assembly.py`) | Loosen it, add a lead-in, or hold it another way. The message says where. At a pocket's ceiling, deepen the pocket by a layer |
| slips out of a thin print | A bigger lip or hook. 0.5 mm of overlap or more |

It assumes a tuned printer. It doesn't know about warping, stringing, bad bed adhesion or loose belts.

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
| Fit too tight or too loose | One caliper reading of the printed hole and of the part. Correct by that difference once, then remove the need for it |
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

`check_print.py` uses fixed angles and widths, so it can warn about something that prints fine, or pass something fussy. The slice is the better witness for small details.
