#!/usr/bin/env python3
"""Makes the small test print that settles a fit before the real part is printed.

  Cut the real feature out of the finished part (best: same walls, depth, ribs and direction):
    python3 fit_test.py crop part.stl --box X0 Y0 Z0 X1 Y1 Z1 -o test.stl
  A row of holes in rising sizes, for hardware or a shaft (d = across flats for a nut):
    python3 fit_test.py holes --round 6 --depth 3.2 --sizes 5.9 6.0 6.1 6.2 6.3 -o test.stl
    python3 fit_test.py holes --hex 5.5 --depth 2.6 --sizes 5.6 5.7 5.8 5.9 -o test.stl
    python3 fit_test.py holes --round 8 --depth 10 --sizes 8.2 8.3 8.4 8.5 --pin 8 -o test.stl
  Add --upright if the real hole's axis lies flat while printing; those come out a different size.

Hole 1 is at the end with the cut corner. Each has that many small notches beside it, so nothing relies on tiny text.
"""
import argparse
import manifold3d as m3
from common import *

M = m3.Manifold


def cyl(d, h, n=128):
    return prism(d, h, n)


def save(s, path):
    m = s.to_mesh(); t = trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts)); t = on_bed(t); t.export(path)
    print(f"{path}: {np.round(t.extents, 2).tolist()} mm, {t.volume / 1000:.2f} cm3, watertight {t.is_watertight}")


P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = P.add_subparsers(dest="mode", required=True)
c = sub.add_parser("crop"); c.add_argument("file"); c.add_argument("--box", type=float, nargs=6, required=True); c.add_argument("-o", required=True)
h = sub.add_parser("holes"); h.add_argument("--round", type=float); h.add_argument("--hex", type=float); h.add_argument("--depth", type=float, required=True)
h.add_argument("--sizes", type=float, nargs="+", required=True); h.add_argument("--pin", type=float, help="also print a loose pin of this diameter")
h.add_argument("--wall", type=float, default=2.4); h.add_argument("--floor", type=float, default=0.8); h.add_argument("--upright", action="store_true"); h.add_argument("-o", required=True)
a = P.parse_args()

if a.mode == "crop":
    t = load(a.file); b = np.array(a.box).reshape(2, 3); lo, hi = b.min(0), b.max(0)
    s = M(m3.Mesh(np.asarray(t.vertices, np.float32), np.asarray(t.faces, np.uint32))) ^ M.cube((hi - lo).tolist()).translate(lo.tolist())
    if s.volume() < 1: raise SystemExit("that box holds almost none of the part")
    n = len(s.decompose())
    if n > 1: print(f"note: the cut leaves {n} loose pieces; widen the box if they should be joined")
    if lo[2] > t.bounds[0][2] + 0.01: print("note: the cut starts above the part's own first layer, so it prints with a different first layer than the real part")
    save(s, a.o)
else:
    if (a.round is None) == (a.hex is None): P.error("give --round or --hex")
    n = 6 if a.hex else 128
    span = max(a.sizes) / (np.cos(np.pi / 6) if a.hex else 1); pitch = max(span + a.wall, 1.8 * len(a.sizes) + 1.2); W = span + 2 * a.wall + 1.2; H = a.depth + a.floor
    s = M.cube([pitch * len(a.sizes) + a.wall, W, H]) - M.cube([2.4, 2.4, H * 3], True).rotate([0, 0, 45])
    for i, d in enumerate(a.sizes):
        x, y = a.wall / 2 + pitch * (i + 0.5), W - a.wall - span / 2
        s -= cyl(d, a.depth + 1, n).translate([x, y, a.floor])
        s -= cyl(min(2.5, d * 0.5), H * 3, 32).translate([x, y, -H])  # push the hardware back out from below
        for k in range(i + 1): s -= M.cube([0.8, 1.2, H * 3], True).translate([x + (k - i / 2) * 1.8, 0, 0])
        print(f"hole {i + 1}: {d} mm")
    if a.upright: s = s.rotate([90, 0, 0])
    if a.pin:
        bb = s.bounding_box(); s += cyl(a.pin, a.depth + 8).translate([bb[0] + a.pin / 2, bb[4] + a.pin / 2 + 5, bb[2]])
    save(s, a.o)
