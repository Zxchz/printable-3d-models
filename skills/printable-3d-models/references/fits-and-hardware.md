# Fits and hardware

Contents: how far off prints are · gaps · hardware sizes · magnets and sealing them in · nuts and screws · bearings and shafts · results from real prints

**Always write whether a number is per side or across the full width.** Half of all fit mistakes are this. Here "across" means hole minus part, so a 6.0 mm magnet in a 6.3 mm hole has 0.3 across and 0.15 per side.

## How far off prints are

Design for the whole range, not the middle. Measured on ordinary printers, as printed size minus drawn size:

| Feature | Usual error across |
|---|---|
| Hole of 5 mm | 0.17 to 0.25 small |
| Hole of 10 mm | 0.1 to 0.17 small |
| Hole of 22 mm | about 0.1 small |
| Outside size | 0 to 0.2 small, with a seam ridge on top |

The error is mostly the same for every hole on one print, so many holes don't average out. `virtual_print.py` uses these figures. If a fit passes there, it has room to spare on a typical tuned printer.

## Gaps between two printed parts

| Fit | Across | Behaves like |
|---|---|---|
| Press | 0 to 0.1 | Works on one printer and not the next. Use it only as a helper to something that holds by shape |
| Snug | 0.2 to 0.3 | May need a push or a scrape. Only where a tight result is harmless |
| Sliding, turning | 0.4 to 0.6 | Moves freely. PETG, ASA and TPU need the upper end |
| Up-and-down play between separate parts | 0.2 to 0.3 | 0.1 is half a layer, so it can vanish. Let one chosen face carry the load |
| Loose, always goes in | 0.8 | Lids, covers, alignment only |
| Printed in place | 0.6 to 1.0 | 0.3 to 0.5 per side. Vertical gaps: at least 2 layers, better 3 |

Why it varies: small holes print undersized (often 0.1 to 0.3 mm across), outside corners bulge, the seam leaves a ridge, and filaments differ. Ways to need less precision:

- Three or four small contact pads instead of a full round contact.
- A lead-in chamfer of 0.5 to 1 mm on both parts.
- A groove for the seam, or a seam placed where nothing rubs.
- Relief in inside corners, so a square peg doesn't ride on rounded corners.
- Set hole correction in the CAD or the slicer, never both.

## Hardware sizes (mm; measure theirs if it matters)

| Screw | Clearance hole | Screw cuts its own thread | Nut across flats × height | Nut pocket across flats × depth | Common brass insert hole |
|---|---|---|---|---|---|
| M2 | 2.4 | 1.7 | 4.0 × 1.6 | 4.4 × 2.1 | 3.2 |
| M2.5 | 2.9 | 2.1 | 5.0 × 2.0 | 5.4 × 2.5 | 4.0 |
| M3 | 3.4 | 2.6 | 5.5 × 2.4 | 5.9 × 2.9 | 4.0 |
| M4 | 4.5 | 3.4 | 7.0 × 3.2 | 7.4 × 3.7 | 5.6 |
| M5 | 5.5 | 4.3 | 8.0 × 4.7 | 8.4 × 5.2 | 6.4 |

- Button and socket heads need about 0.5 mm extra across the head. Look up the head size of the exact type.
- Screws straight into plastic: engage at least twice the diameter, leave a wall of about one diameter around it, and expect it to wear if opened often.
- Inserts: the listed holes are finished sizes. Many printers need 0.1 to 0.3 mm more in the CAD. Make the hole at least 1 mm deeper than the insert, and follow the maker's sheet.
- Printed threads: M6 and larger, axis upright, with clearance. Use nuts or inserts for smaller sizes.
- Screw length: clamped thickness + washer + nut height + 1 mm. Check that the tip doesn't hit a floor.

## Nuts

Leave the pocket loose and let the screw pull the nut against a shoulder. What stops it turning is the hexagon, not friction. Don't add grip ribs. If it must stay in before the screw arrives, slide it in from the side through a slot with a small bump behind it, or cover it. Leave 2 mm or more of plastic under a nut that takes load.

## Magnets

Listed sizes are nominal. Discs are commonly ±0.1 mm, sometimes more, and the coating chips if forced.

**Hold them by shape.** Choose with the person, since each has a price:

- **Sealed in during a pause:** no screws, nothing loose, best looking. Can't be undone, and only the skin over the magnet holds it.
- **Under a cover, lip or in a slot:** can be opened and fixed. Adds parts or screws.
- **Glue**, if they accept it. **A press fit** alone is a gamble, because real magnets and real holes each vary by more than the squeeze.

Pocket: 0.4 across, and 0.2 to 0.3 deeper than the tallest magnet or stack they own. If the pocket is open and gets a cover, that is all it needs.

### Sealing them in

- **Skin over the magnet:** thinner pulls harder and breaks sooner. Work out pull and strength for each whole-layer thickness from 0.4 to 1.0 mm and take the knee of the curve for what the object is meant to feel like. On one 6 x 3 mm design the sums favoured 0.5 to 0.6 for a strong pull that survives normal use, and 0.8 or more to pass a hard drop as well. Support the floor well around the magnet, so that a knock bends the skin instead of tearing its edge.
- **Magnets low in the part** are held down by the steel plate. High ones can jump to the hotend.
- **Pocket tops on a whole layer.** Then make the print file with `scripts/add_pause.py`, which adds the pause and slices the file again to prove where it stops. Send only that file. If a design page also offers a download without the pause, say so clearly or replace it, since printing the wrong one wastes the whole part.
- For several colours in one project, set `extruder` for each part in the 3MF's `Metadata/model_settings.config`, then add the pause.
- **It has to work the first time,** so give it room: 0.4 across, a 0.5 mm lead-in, and 0.2 to 0.3 above the tallest magnet, so that nothing stands proud when the nozzle comes back. Take up the play with a lower magnet seat rather than a tighter pocket. If a rattle would spoil it, use a cover instead.
- Give a check for direction that works while the pockets are open.

**Think about all of them at once:**

- Neighbours pull and flip each other while being loaded. A slot that is open on one side lets the next magnet pull the last one out. Every seat must be closed in the direction of every pull it will feel, *during* assembly too. If necessary, close each seat before the next magnet comes near.
- Work out the polarity of each one and give a way to mark it, such as a dot on the same face of every magnet as it comes off the stack.
- Pull falls quickly with distance. Plastic between two magnets (0.4 to 0.8 mm) softens the snap and protects them. Shop figures are for thick steel plate with no gap, so real pull is far lower.
- Ordinary neodymium grades weaken above about 80 °C.
- Magnets that can come loose are a serious swallowing hazard for children. Say so once if they could get out.

## Bearings and shafts

- 608: 22 outside, 8 bore, 7 wide. Seat at 22.3 to 22.4, and clamp the outer ring between a lip and a cover, or close a split seat with a screw. Nothing may touch the inner ring or the shields.
- A screw or metal pin makes a better axle than a printed one. Printed on printed works for slow, light turning with 0.4 to 0.6 across. PLA against PETG squeaks and wears less than PLA on PLA.
- Vertical holes come out rounder than flat-lying ones, so print pivots with the axis upright.

## Results from real prints

These beat any table. When the person has results of their own, use those, and record them as `"tested"` in `assembly.json`.

| Printer, material | Tried | Result |
|---|---|---|
| Bambu X2D, PLA+ | 5 mm magnet, crush ribs leaving 4.91 mm | Loose |
| Bambu X2D, PLA+ | same, ribs leaving 4.71 mm | Still loose. More squeeze on thin ribs didn't solve it |
| Bambu X2D, PLA+ | M3 nut in a pocket 0.2 mm over, plus grip ribs | Would not go in |
| Bambu X2D, PLA+ | magnets slid into open-edged slots | Each new magnet pulled the earlier ones out |
| Bambu X2D, PETG | washer with small grip bumps starting on the bed | First-layer trim removed the bumps' base and the inner wall came away |
| Bambu X2D, PLA+ | magnets fed under a covered pocket | Loaded and stayed in |

Sources: [Protolabs Network fasteners](https://www.hubs.com/knowledge-base/how-assemble-3d-printed-parts-threaded-fasteners/), [AdderCAD screw holes](https://addercad.com/3d-print-screw-hole-sizes), [insert hole tables](https://supra.silvia.dev/reference/heat-set-insert-hole-sizes), [CNC Kitchen on insert holes](https://www.cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong), [HackerSCAD fits](https://hackerscad.com/guides/fits.html). Errors: [FitCheck](https://fitcheck.bakedbean3d.com/data/), [X1C rings](https://www.euspen.eu/knowledge-base/ICE26126.pdf), [P1S](https://pmc.ncbi.nlm.nih.gov/articles/PMC13467066/), [MK4 and A1 mini](https://pmc.ncbi.nlm.nih.gov/articles/PMC13682621/). Fit tables online are mostly from makers and vendors, and disagree by about 0.1 mm a side. Nut pockets here are looser than the tables, because of the result above, and 0.5 deeper than the nut, because a ceiling over a pocket sags.
