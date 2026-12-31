# Print rules (FDM, 0.4 mm nozzle, 0.2 mm layers)

Starting values, not laws. Sources differ, so tight cases need a slice or a test piece. Angles are from vertical.

| Feature | Use | Limit | Notes |
|---|---|---|---|
| Wall | 1.2 to 1.6 mm | 0.8 mm | Steps of one line look best: about 0.45, 0.87, 1.3, 1.7 mm |
| Floor or roof | 0.8 to 1.0 mm | 0.6 mm | Whole layers. A roof over a gap needs 4 or more |
| Overhang | up to 45° | 55 to 60° on well-cooled PLA | Past that, chamfer, split or support |
| Flat ledge into air | none | 0.8 mm | Use a 45° chamfer under it |
| Bridge | 5 mm | 10 mm | Both ends must rest on something. Expect sag on longer ones |
| Hole | 2 mm | 1 mm | Prints small. Drill if it matters |
| Standing pin | 5 mm | 3 mm | Below that it snaps between layers. Use a screw or metal pin, or print it lying down |
| Raised text | stroke 0.8, height 0.4 to 0.6 | stroke 0.6 | Bold sans, letters 5 mm or taller on top faces |
| Cut-in text | stroke 0.8, depth 0.4 to 0.6 | stroke 0.5 | |
| Gap between surfaces printed together | 0.3 to 0.5 mm | 0.2 mm | Below that they fuse |

Heights come out as whole layers, so make pocket depths, floors and skins multiples of the layer height, or a 3.3 mm pocket may turn out 3.2.

## The first layers

- Slicers trim the first layer inward (0.15 mm a side on stock 0.4 mm Bambu profiles, sometimes 0) to cancel the bulge called elephant foot. **Small bumps, ribs and teeth that start on the bed can lose their first layer, and the next layer is then printed over air.** Start such features 0.4 mm up with a 45° lead-in, or turn the trim off for that part.
- A small bottom chamfer also cancels the bulge. Don't stack a chamfer and the trim without looking at layer 2 in the slice.
- Use chamfers on edges that touch the bed. A rounded bottom edge begins as a flat overhang. Fillets are fine on vertical edges and on top.
- Give a part at least a few square centimetres on the bed, or a brim. Consider a brim once height passes about four times the narrowest base width.
- Large flat parts curl at sharp corners. Round the outline, and avoid big solid blocks, most of all in ABS or ASA.

## Holes on their side

A round hole with a flat-lying axis droops at the top. Above about 6 mm, use a teardrop, a flat-topped roof (45° sides), or an octagon. Below that it usually closes well enough to drill or run a screw through.

## Overhangs without supports

- Lay the part on another face, or split it at the widest plane and join the halves with screws or pins.
- Counterbore or nut pocket on the bed side: its roof is a ring over nothing. Leave one 0.2 mm layer across the screw hole, which prints as a bridge, and pierce it with the screw. Or put the pocket on top.
- Close a cavity with a 45° roof instead of a flat one.
- If supports are needed, keep them off surfaces that show, slide or fit.

## Mesh

- STL has no units, and slicers read it as millimetres. 3MF stores units and separate parts, so prefer it for several parts or colours.
- Export with 0.01 mm deviation and an angle of 5 to 10°. Coarse circles make holes small, because the flats cut inside the true circle.
- Every body must be closed, face outward and not overlap another one. Join touching bodies with a real overlap or union, because a shared edge or face alone is not a joint.

## Other nozzles and resin

With other nozzles, scale walls and text by nozzle width, and pass `--line` and `--layer` to `check_print.py`. For resin: walls 0.4 mm or more (1 to 2 mm is safer), clearance about 0.5 mm, unsupported ledges up to 3 mm, and drain holes of 3.5 mm or more in every hollow, cups included. The slicer check here is FDM only.

Sources: [Prusa modelling guide](https://help.prusa3d.com/article/modeling-with-3d-printing-in-mind_164135), [Prusa elephant foot](https://help.prusa3d.com/article/elephant-foot-compensation_114487), [Protolabs Network FDM guide](https://www.hubs.com/knowledge-base/how-design-parts-fdm-3d-printing/), [UltiMaker](https://ultimaker.com/learn/design-for-fff-3d-printing-maximize-your-success/), [Formlabs](https://formlabs.com/support/Design-Specs/). Text sizes, standing pins and bed contact also include judgment.
