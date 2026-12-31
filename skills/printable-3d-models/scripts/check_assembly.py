#!/usr/bin/env python3
"""Do the parts and the bought hardware go together, clear each other, and move? Measured on the meshes.

  python3 check_assembly.py assembly.json

{"print_error": 0.1,
 "parts": {
   "base":   {"file": "base.stl"},
   "lid":    {"file": "lid.stl", "at": [0, 0, 12], "turn": [180, 0, 0]},
   "magnet": {"disc": [6, 3], "at": [10, 0, 3.6], "tol": 0.1},
   "nut":    {"hex": [5.5, 2.4], "at": [0, 0, 1.2], "tol": 0.1},
   "bar":    {"box": [4, 4, 20], "at": [0, 0, 10]}},
 "clear":  [{"a": "lid", "b": "base", "min": 0.2, "max": 0.4}],
 "touch":  [["magnet", "base"]],
 "press":  [{"name": "magnet in ribs", "hole": 5.7, "part": 6.0, "part_tol": 0.05, "max": 0.45}],
 "moves":  [{"name": "drop the magnet in", "part": "magnet", "from": [0, 0, 15], "against": ["base"], "min": 0.05},
            {"name": "turn the lid", "part": "lid", "axis": [0, 0, 1], "about": [0, 0, 0], "degrees": [0, 360], "against": ["base"], "min": 0.1}],
 "hold":   [{"name": "magnet can't fall out", "part": "magnet", "to": [0, 0, 5], "against": ["base", "lid"]}]}

Sizes are mm. disc is [diameter, height], hex is [across flats, height]; both are centred on "at", with height along Z before "turn".
A hex has two corners on the X axis, like build123d's RegularPolygon.
Put hardware in the middle of its play, not resting on a wall, or the closest gap reads as zero. Use "touch" for real contact.
"at" moves a file part from where its file puts it. "turn" is degrees about X, then Y, then Z, applied first.
"print_error" is how far a printed gap may be off, in total. "tol" is how far bought hardware may be off its nominal size.
clear   the gap must stay at least "min" at the nominal size, and must not vanish in the worst case. This counts for
        up-and-down play between separate parts as well as for sideways gaps
press   hole minus part, checked against print error: a squeeze smaller than the error is not a press fit.
        It stays a warning until "tested": true says that a printed test piece held
        Add "permanent": true to a clear or press fit that can't be undone, such as a one-way snap. It fails until tested.
moves   the part travels from an offset (or through degrees) to its place without hitting anything
hold    the opposite: the part must be blocked on the way out
Every pair that is not listed under "clear", "touch" or "press" must simply not overlap.
"""
import itertools, os, sys
import manifold3d as m3
from common import *


def solid(mesh):
    m = m3.Manifold(m3.Mesh(np.asarray(mesh.vertices, np.float32), np.asarray(mesh.faces, np.uint32)))
    if m.status() != m3.Error.NoError or m.volume() <= 0:
        sys.exit("one of the meshes is not a closed solid; run check_print.py on it first")
    return m


def make(p, folder, grow=0.0):
    if "file" in p:
        mesh = load(os.path.join(folder, p["file"]))
        bodies = [b for b in mesh.split(only_watertight=False) if b.volume > 0]
        s = m3.Manifold.batch_boolean([solid(b) for b in bodies], m3.OpType.Add) if len(bodies) > 1 and len(bodies) == len(mesh.split(only_watertight=False)) else solid(mesh)
    elif "disc" in p:
        d, h = p["disc"]; s = prism(d + grow, h + grow, 128, True)
    elif "hex" in p:
        d, h = p["hex"]; s = prism(d + grow, h + grow, 6, True).rotate([0, 0, 30])
    elif "box" in p:
        s = m3.Manifold.cube([v + grow for v in p["box"]], True)
    else:
        sys.exit(f"a part needs file, disc, hex or box: {p}")
    return s.rotate(p.get("turn", [0, 0, 0])).translate(p.get("at", [0, 0, 0]))


def spin(s, axis, about, deg):
    T = trimesh.transformations.rotation_matrix(np.radians(deg), axis, about)
    return s.transform(T[:3])


def main(path):
    J = json.load(open(path)); folder = os.path.dirname(os.path.abspath(path)); err = J.get("print_error", 0.1)
    R = Report()
    S = {k: make(p, folder) for k, p in J["parts"].items()}
    BIG = {k: make(p, folder, p.get("tol", 0)) for k, p in J["parts"].items()}
    known = set(S)
    def names(*ks):
        for k in ks:
            if k not in known: sys.exit(f"unknown part {k!r}; parts are {sorted(known)}")
    gap = lambda a, b: a.min_gap(b, 5.0)
    over = lambda a, b: (a ^ b).volume()
    skip = set()

    for c in J.get("clear", []):
        names(c["a"], c["b"]); skip.add(frozenset((c["a"], c["b"])))
        v = over(S[c["a"]], S[c["b"]]); g = 0 if v > 1e-3 else gap(S[c["a"]], S[c["b"]])
        tol = sum(J["parts"][k].get("tol", 0) / 2 for k in (c["a"], c["b"])) + err
        label = f"{c['a']} to {c['b']}"
        if v > 1e-3: R.add("FAIL", "overlap", f"{label}: {v:.2f} mm3 inside each other")
        elif g < c.get("min", 0) - 5e-3: R.add("FAIL", "too close", f"{label}: {g:.3f} mm, wanted at least {c['min']}")
        elif g <= tol and not c.get("tested"): R.add("FAIL", "gap is a guess", f"{label}: {g:.3f} mm, but the print and the hardware can be off by {tol:.2f}, so it may bind. Open it, or prove it with a test piece")
        elif "max" in c and g > c["max"] + 5e-3: R.add("WARN", "sloppy", f"{label}: {g:.3f} mm, wanted at most {c['max']}")
        else: R.add("NOTE", "clear", f"{label}: {g:.3f} mm at the closest point")
    for a, b in J.get("touch", []):
        names(a, b); skip.add(frozenset((a, b)))
        v = over(S[a], S[b]); g = gap(S[a], S[b])
        if v > 0.05: R.add("FAIL", "overlap", f"{a} and {b}: {v:.2f} mm3 inside each other")
        elif g > 0.05: R.add("FAIL", "not touching", f"{a} and {b} are {g:.3f} mm apart")
    for a, b in itertools.combinations(S, 2):
        if frozenset((a, b)) not in skip:
            v = over(S[a], S[b])
            if v > 0.01: R.add("FAIL", "overlap", f"{a} and {b}: {v:.2f} mm3 inside each other")

    for c in J.get("clear", []) + J.get("press", []):
        if c.get("permanent") and not c.get("tested"):
            R.add("FAIL", "permanent and untested", f"{c.get('name') or c['a'] + ' to ' + c['b']}: it can't be undone, so a test piece must cover this fit before the full part is printed")
    if err < 0.1: R.add("WARN", "optimistic", f"print_error is {err}; use 0.1 or more unless this printer has been measured")
    for p in J.get("press", []):
        sq = p["part"] - p["hole"]; tol = err + p.get("part_tol", 0.05); lo, hi = sq - tol, sq + tol
        text = f"{p['name']}: squeeze {sq:.2f} mm, really {lo:.2f} to {hi:.2f}"
        if sq <= 0: R.add("FAIL", "no grip", f"{text}; the hole is not smaller than the part")
        elif lo <= 0: R.add("FAIL", "grip is a guess", f"{text}, so it can come out loose. Print a test piece, or hold it by shape (a cap, a lip or a slot)")
        elif hi > p.get("max", 0.45): R.add("WARN", "may split", f"{text}; over {p.get('max', 0.45)} mm can crack the wall or refuse to go in")
        elif not p.get("tested"): R.add("WARN", "untested press fit", text + '. The sum works, but only a test piece proves a press fit; set "tested": true once one has held')
        else: R.add("NOTE", "press", text + ", and a test piece held")

    for m in J.get("moves", []) + [dict(h, hold=True) for h in J.get("hold", [])]:
        names(m["part"], *m["against"]); part = BIG[m["part"]] if not m.get("hold") else S[m["part"]]
        others = [(k, S[k]) for k in m["against"]]
        if "degrees" in m:
            a0, a1 = m["degrees"]; steps = np.linspace(a0, a1, max(2, int(abs(a1 - a0) / m.get("step", 2)) + 1))
            poses = [(f"{t:.0f} deg", spin(part, m["axis"], m.get("about", [0, 0, 0]), t)) for t in steps]
        else:
            off = np.array(m.get("from", m.get("to")), float); n = max(2, int(np.linalg.norm(off) / m.get("step", 0.25)) + 1)
            poses = [(f"{np.round(off * t, 2).tolist()}", part.translate((off * t).tolist())) for t in np.linspace(1, 0, n)]
        worst = (9e9, "", ""); hit = None
        for label, pose in poses:
            for k, o in others:
                v = over(pose, o)
                if v > 0.02 and (hit is None or v > hit[0]): hit = (v, k, label)
                if v <= 0.02:
                    g = gap(pose, o)
                    if g < worst[0]: worst = (g, k, label)
        if m.get("hold"):
            if hit: R.add("NOTE", "held", f"{m['name']}: {hit[1]} blocks it")
            else: R.add("FAIL", "not held", f"{m['name']}: nothing stops it on that path")
        elif hit: R.add("FAIL", "blocked", f"{m['name']}: hits {hit[1]} by {hit[0]:.2f} mm3 at {hit[2]}")
        elif worst[0] < m.get("min", 0): R.add("WARN", "tight path", f"{m['name']}: only {worst[0]:.3f} mm from {worst[1]} at {worst[2]}, wanted {m['min']}")
        else: R.add("NOTE", "moves", f"{m['name']}: clear in {len(poses)} positions, closest {worst[0]:.3f} mm")
    R.show(os.path.basename(path), limit=20)
    finish({path: R})


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"): print(__doc__); sys.exit(0 if len(sys.argv) == 2 else 2)
    main(sys.argv[1])
