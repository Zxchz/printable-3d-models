# Fits and hardware

Contents: gaps · hardware sizes · magnets and sealing them in · nuts and screws · bearings and shafts · results from real prints

**Always write whether a number is per side or across the full width.** Half of all fit mistakes are this. Here "across" means hole minus part, so a 6.0 mm magnet in a 6.3 mm hole has 0.3 across and 0.15 per side.

## Gaps between two printed parts

| Fit | Across | Behaves like |
|---|---|---|
| Press | 0 to 0.1 | Needs force. Changes with every filament. Test first |
| Snug | 0.2 to 0.3 | Goes on by hand and stays put |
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
| M2 | 2.4 | 1.7 | 4.0 × 1.6 | 4.3 × 1.9 | 3.2 |
| M2.5 | 2.9 | 2.1 | 5.0 × 2.0 | 5.4 × 2.3 | 4.0 |
| M3 | 3.4 | 2.6 | 5.5 × 2.4 | 5.9 × 2.8 | 4.0 |
| M4 | 4.5 | 3.4 | 7.0 × 3.2 | 7.4 × 3.6 | 5.6 |
| M5 | 5.5 | 4.3 | 8.0 × 4.7 | 8.4 × 5.1 | 6.4 |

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
- **Glue**, if they accept it. **A press fit**, only at a size proven by a test piece.

Pocket: 0.3 to 0.4 across, and 0.2 to 0.3 deeper than the tallest magnet or stack they own.

### Sealing them in

- **Skin over the magnet:** thinner pulls harder and breaks sooner. A 0.68 mm PLA skin over a stacked pair was judged likely to crack in a waist-high drop (a review, not a print). Start at 1.0 mm in PLA, or 0.8 in PETG, and go thinner only if a drop, as well as a slam, was worked out for it. One wall must not be the only thing between a child and two magnets.
- **Magnets low in the part** are held down by the steel plate. High ones can jump to the hotend.
- **Pocket tops on a whole layer.** Then make the print file with `scripts/add_pause.py`, which adds the pause and slices the file again to prove where it stops. Send only that file. If a design page also offers a download without the pause, say so clearly or replace it, since printing the wrong one wastes the whole part.
- For several colours in one project, set `extruder` for each part in the 3MF's `Metadata/model_settings.config`, then add the pause.
- **Test piece:** one pocket with its real skin and pause, a few minutes long. It settles drop-in fit, nozzle clearance, sagging and whether the magnet stays down, before hours of printing that can't be undone.
- Give a check for direction that works while the pockets are open.

**Think about all of them at once:**

- Neighbours pull and flip each other while being loaded. A slot that is open on one side lets the next magnet pull the last one out. Every seat must be closed in the direction of every pull it will feel, *during* assembly too. If necessary, close each seat before the next magnet comes near.
- Work out the polarity of each one and give a way to mark it, such as a dot on the same face of every magnet as it comes off the stack.
- Pull falls quickly with distance. Plastic between two magnets (0.4 to 0.8 mm) softens the snap and protects them. Shop figures are for thick steel plate with no gap, so real pull is far lower.
- Ordinary neodymium grades weaken above about 80 °C.
- Magnets that can come loose are a serious swallowing hazard for children. Say so once if they could get out.

## Bearings and shafts

- 608: 22 outside, 8 bore, 7 wide. Start the seat at 22.1 to 22.2 with a lip that touches only the outer ring, and test it.
- A screw or metal pin makes a better axle than a printed one. Printed on printed works for slow, light turning with 0.4 to 0.6 across. PLA against PETG squeaks and wears less than PLA on PLA.
- Vertical holes come out rounder than flat-lying ones, so print pivots with the axis upright.

## Results from real prints

These beat any table. Add the person's own results when they report them.

| Printer, material | Tried | Result |
|---|---|---|
| Bambu X2D, PLA+ | 5 mm magnet, crush ribs leaving 4.91 mm | Loose |
| Bambu X2D, PLA+ | same, ribs leaving 4.71 mm | Still loose. More squeeze on thin ribs didn't solve it |
| Bambu X2D, PLA+ | M3 nut in a pocket 0.2 mm over, plus grip ribs | Would not go in |
| Bambu X2D, PLA+ | magnets slid into open-edged slots | Each new magnet pulled the earlier ones out |
| Bambu X2D, PETG | washer with small grip bumps starting on the bed | First-layer trim removed the bumps' base and the inner wall came away |
| Bambu X2D, PLA+ | magnets fed under a covered pocket | Loaded and stayed in |

Sources: [Protolabs Network fasteners](https://www.hubs.com/knowledge-base/how-assemble-3d-printed-parts-threaded-fasteners/), [AdderCAD screw holes](https://addercad.com/3d-print-screw-hole-sizes), [insert hole tables](https://supra.silvia.dev/reference/heat-set-insert-hole-sizes), [CNC Kitchen on insert holes](https://www.cnckitchen.com/blog/are-our-heat-set-insert-datasheets-wrong), [HackerSCAD fits](https://hackerscad.com/guides/fits.html). Fit tables online are mostly from makers and vendors, and disagree by about 0.1 mm a side. Nut pockets here are 0.1 looser than the tables, because of the result above.
