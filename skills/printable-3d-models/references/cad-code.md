# CAD code (build123d)

Default to build123d: exact geometry, STEP out, real fillets. Use OpenSCAD only if asked, or if the source is already OpenSCAD.

## Habits that prevent faults

- Put every dimension in a named parameter at the top, with its unit and whether a gap is per side or across. Derive sizes from each other (`pocket_d = magnet_d + gap`), so one change can't leave the rest behind.
- Give assembled parts one shared origin and use the same parameters on both sides of a fit.
- Let cutters run 0.1 to 1 mm past the face they cut. Coincident faces leave zero-thickness skins.
- Make bodies overlap by at least 0.2 mm before a union. Parts that only touch stay separate, and slicers then treat them oddly.
- Build in the order: base shape, cuts, fillets and chamfers last. If a fillet fails, make it smaller or select fewer edges. Don't wrap it in a silent `try`, or the part ships without it.
- After each stage, assert `part.is_valid`, `len(part.solids()) == expected` and a sensible bounding box.
- Select faces and edges by position or size rather than by index, because indexes move when the model changes.

## Skeleton (tested with 0.15)

```python
from build123d import *

plate_x, plate_y, plate_z = 40, 30, 6
screw_hole = 3.4            # M3 clearance, diameter
nut_af, nut_depth = 5.9, 2.8  # across flats: 5.5 nut + 0.4 across

with BuildPart() as p:
    with BuildSketch():
        RectangleRounded(plate_x, plate_y, 4)
    extrude(amount=plate_z)
    with Locations((0, 0, plate_z)):
        Hole(screw_hole / 2)
    with BuildSketch(Plane.XY.offset(plate_z)):
        RegularPolygon(nut_af / 2, 6, major_radius=False)   # False = size across flats
    extrude(amount=-nut_depth, mode=Mode.SUBTRACT)

part = p.part
assert part.is_valid and len(part.solids()) == 1
export_step(part, "plate.step")
export_stl(part, "plate.stl", tolerance=0.01, angular_tolerance=0.1)
```

3MF: `m = Mesher(); m.add_shape(part, linear_deflection=0.01, angular_deflection=0.1); m.write("plate.3mf")`

`RegularPolygon` measures to the corners unless `major_radius=False`. That one default makes a nut pocket 13% too small.

## Teardrop cutter for a hole lying along Y

```python
def teardrop(d, length):
    r = d / 2; s = 2 ** 0.5
    with BuildPart() as t:
        with BuildSketch(Plane.XZ):
            Circle(r)
            Polygon((-r / s, r / s), (r / s, r / s), (0, r * s), align=None)
        extrude(amount=length / 2, both=True)
    return t.part
```

## Working from a mesh

For an STL they sent, check it first with `check_print.py`. For cuts and joins on a mesh, use `trimesh.boolean` with `engine="manifold"`, which gives closed results from closed input. Work on a copy. If the original has faults you didn't cause, say so and fix only what the job needs.

## Print layout

Turn the part to its print orientation and set its lowest point to z=0 before export. Keep the assembled positions in a separate file for `check_assembly.py` and `render.py`. For matching parts, model once and export twice.
