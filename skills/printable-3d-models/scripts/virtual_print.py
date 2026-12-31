#!/usr/bin/env python3
"""A test print in software: rebuilds the part from the slicer's real toolpaths, at both ends of what printers do.

  python3 virtual_print.py part.stl [more.stl ...] --printer "Bambu Lab X2D" [--bodies 2] [--error 0.1] [same options as slice_check.py]

Writes two solids beside each STL, in the same coordinates:
  part.fat.stl    holes tight, outsides swollen, first layer squashed wider, ceilings over air sagging about a layer
  part.thin.stl   outsides small, holes wide
Both carry what the slicer did to the part: trimmed first layer, heights rounded to layers, details it dropped, holes it filled.

Finds joints and gaps that fuse, and parts that come out in pieces.
check_assembly.py picks both files up by itself and repeats every fit, movement and hold on them, so run this first.

--error is mm per side. Measured prints explain the default: small holes come out 0.1 to 0.25 mm narrow across, outsides
0 to 0.2 mm small. So fat closes holes by 1.2 x error a side and grows outsides by 0.5 x; thin does 0.5 x and 1 x.
"""
import os, tempfile
import manifold3d as m3
import slice_check as sc
from common import *

TINY = 0.15  # mm3; smaller crumbs are slicing noise


def layers_as_printed(mesh, L, shift):
    """[(bottom, top, plastic)] in the mesh's own X and Y. Infill gaps count as solid; anything the slicer left out does not."""
    out, low = [], 0.0
    for z in sorted(L):
        lines = [(w, p) for f, w, p in L[z] if f not in sc.SKIP]
        if not lines: continue
        put = shapely.affinity.translate(unary_union([sc.LineString(p).buffer(w / 2) for w, p in lines]), -shift[0], -shift[1])
        area = section(mesh, min((low + z) / 2 + 0.0037, mesh.bounds[1][2] - 1e-4))
        core = area.buffer(-0.7).intersection(put.buffer(4))  # fill between the walls, only where walls were printed
        a = unary_union([put, core]).buffer(0.06).buffer(-0.06)
        out.append((low, z, a)); low = z
    return out


def offset(area, out, hole):
    """Moves outer edges outward by out, and hole edges into the hole by hole."""
    return unary_union([Polygon(p.exterior).buffer(out).difference(unary_union([Polygon(r).buffer(-hole) for r in p.interiors])) for p in polys(area)])


def build(layers, out, hole, squash, sag):
    """Stacks the layers into one solid."""
    grown = [offset(a, out + (squash if n == 0 else 0), hole + (squash if n == 0 else 0)) for n, (_, _, a) in enumerate(layers)]
    if sag:  # plastic laid over air hangs down about a layer, away from the walls that hold it
        for n in range(1, len(grown)):
            hang = grown[n].difference(grown[n - 1].buffer(0.45))
            if not hang.is_empty: grown[n - 1] = unary_union([grown[n - 1], hang.buffer(0.01)])
    slabs = []
    for (lo, hi, _), a in zip(layers, grown):
        rings = [r for p in polys(a.simplify(0.008)) if p.area > 0.02 for q in [shapely.geometry.polygon.orient(p)] for r in (q.exterior, *q.interiors)]
        if rings:
            cs = m3.CrossSection([np.asarray(r.coords)[:-1] for r in rings])  # outlines run one way, holes the other
            slabs.append(m3.Manifold.extrude(cs, hi - lo + (0.002 if lo else 0)).translate([0, 0, lo - (0.002 if lo else 0)]))
    return m3.Manifold.batch_boolean(slabs, m3.OpType.Add)


def save(s, path, dz):
    m = s.to_mesh()
    t = trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=False)
    t.apply_translation([0, 0, dz]); t.export(path)


def pieces(s):
    return sorted((p.volume() for p in s.decompose() if p.volume() > TINY), reverse=True)


def check(stl, a, machine, process, filament):
    R = Report(); raw = load(stl); dz = raw.bounds[0][2]; mesh = on_bed(raw)
    want = a.bodies or sum(b.volume > 0 for b in mesh.split(only_watertight=False))
    with tempfile.TemporaryDirectory() as work:
        L, cfg, shift, why, _ = sc.slice_mesh(mesh, a, machine, process, filament, work)
    if why: R.add("FAIL", "slicer refused", why); return R
    sc.ignored(R, cfg, a, process, filament)
    lay = layers_as_printed(mesh, L, shift)
    if not lay: R.add("FAIL", "nothing printed", "the slicer laid no plastic for this part"); return R
    stem = os.path.splitext(stl)[0]
    for name, out, hole, squash, sag in (("fat", a.error / 2, a.error * 1.2, a.squash, True), ("thin", -a.error, -a.error / 2, 0, False)):
        s = build(lay, out, hole, squash, sag); save(s, f"{stem}.{name}.stl", dz)
        n = pieces(s)
        if len(n) < want:
            R.add("FAIL", "fuses together", f"on the {name} print, {want} separate bodies become {len(n)}; open the gap that joins them")
        elif len(n) > want:
            R.add("FAIL", "falls apart", f"on the {name} print it is {len(n)} pieces, not {want} (volumes {', '.join(f'{v:.1f}' for v in n[:6])} mm3)")
        else: R.add("NOTE", f"printed {name}", f"{len(n)} piece(s), {sum(n) / 1000:.2f} cm3, saved as {os.path.basename(stem)}.{name}.stl")
    return R


if __name__ == "__main__":
    P = sc.options(__doc__)
    P.add_argument("--bodies", type=int, help="separate bodies the print must have; default: as many as the STL has")
    P.add_argument("--error", type=float, default=0.1, help="mm per side; 0.15 for a badly tuned printer")
    P.add_argument("--squash", type=float, default=0.05, help="extra first-layer spread per side on the fat print")
    a = P.parse_args()
    machine, process, filament = sc.profiles(a, P)
    reports = {s: check(s, a, machine, process, filament) for s in a.files}
    for r in reports.values(): sc.looser(r, P, a, lower=["error", "squash"])
    for s, r in reports.items(): r.show(os.path.basename(s))
    finish(reports, a.json)
