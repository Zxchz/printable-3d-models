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
 "press":  [{"name": "pin in hub", "hole": 5.7, "part": 6.0, "part_tol": 0.05, "max": 0.45}],
 "moves":  [{"name": "drop the magnet in", "part": "magnet", "from": [0, 0, 15], "against": ["base"], "min": 0.05},
            {"name": "turn the lid", "part": "lid", "axis": [0, 0, 1], "about": [0, 0, 0], "degrees": [0, 360], "against": ["base"], "min": 0.1}],
 "hold":   [{"name": "magnet can't fall out", "part": "magnet", "to": [0, 0, 5], "against": ["base", "lid"]}]}

Sizes are mm. disc is [diameter, height], hex is [across flats, height]; both are centred on "at", with height along Z before "turn".
A hex has two corners on the X axis, like build123d's RegularPolygon.
Put hardware in the middle of its play, not resting on a wall, or the closest gap reads as zero. Use "touch" for real contact.
"at" moves a file part from where its file puts it. "turn" is degrees about X, then Y, then Z, applied first.
"print_error" is how far a printed gap may be off, in total. "tol" is how far bought hardware may be off its nominal size.

Run virtual_print.py on the parts first. Its .fat.stl and .thin.stl files are then used by themselves: fits and movements are
repeated with fat prints and oversized hardware, holds with thin prints and undersized hardware. A ceiling that sags into a pocket counts. Print orientation matters,
so the "file" must be the STL that will be printed.

clear   the gap must stay at least "min" at the nominal size, and must not vanish in the worst case. This counts for
        up-and-down play between separate parts as well as for sideways gaps
        "permanent": true, for a step that can't be undone, asks for 0.05 mm to spare on the fat print too
press   hole minus part, checked against print error: a squeeze smaller than the error is not a press fit
snaps   {"name": "lid hook", "length": 12, "thick": 1.6, "hook": 0.8, "gap": 0.2, "material": "PETG", "often": true}
        arm length and thickness, how far the hook reaches past the edge it grabs, and the sideways play it has to give away first
        Checks bending strain with a thick arm and a deep hook, and grip with a shallow one
"tested": "what was seen" on a clear, press or snap accepts a result from a real print that the person already has
moves   the part travels from an offset (or through degrees) to its place without hitting anything
hold    the opposite: the part must be blocked on the way out
Every pair that is not listed under "clear", "touch" or "press" must simply not overlap.
"""
import itertools, os, sys
import manifold3d as m3
from common import *
from lock_checks import report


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
    R = Report(); report(R, path)
    S = {k: make(p, folder) for k, p in J["parts"].items()}
    BIG = {k: make(p, folder, p.get("tol", 0)) for k, p in J["parts"].items()}
    known = set(S)
    FAT, THIN, SMALL = {}, {}, {k: make(p, folder, -p.get("tol", 0)) for k, p in J["parts"].items()}
    for k, p in J["parts"].items():
        if "file" not in p: FAT[k], THIN[k] = BIG[k], SMALL[k]; continue
        f = os.path.join(folder, p["file"]); alt = {w: f"{os.path.splitext(f)[0]}.{w}.stl" for w in ("fat", "thin")}
        if not all(map(os.path.exists, alt.values())): continue
        if min(map(os.path.getmtime, alt.values())) < os.path.getmtime(f):
            R.add("FAIL", "old virtual print", f"{p['file']} changed after its virtual print; run virtual_print.py again"); continue
        FAT[k], THIN[k] = (make(dict(p, file=f"{os.path.splitext(p['file'])[0]}.{w}.stl"), folder) for w in ("fat", "thin"))
    missing = sorted(set(S) - set(FAT))
    if missing: R.add("WARN", "nominal only", f"no virtual print of {', '.join(missing)}, so fits and movements there are checked at the drawn size; run virtual_print.py")
    touching = {frozenset(t) for t in J.get("touch", [])}
    worst_ok = lambda *ks: all(k in FAT for k in ks)
    def names(*ks):
        for k in ks:
            if k not in known: sys.exit(f"unknown part {k!r}; parts are {sorted(known)}")
    gap = lambda a, b: a.min_gap(b, 5.0)
    over = lambda a, b: (a ^ b).volume()
    def spot(a, b):
        q = (a ^ b).bounding_box(); return f"x {q[0]:.1f} to {q[3]:.1f}, y {q[1]:.1f} to {q[4]:.1f}, z {q[2]:.2f} to {q[5]:.2f}"
    def squeezed(a, b, permanent):
        v = over(a, b)
        if v > 0.02: return f"{v:.2f} mm3 of overlap ({spot(a, b)})"
        return "under 0.05 mm left, too little for a step that can't be undone," if permanent and gap(a, b) < 0.05 else ""
    skip = set()

    for c in J.get("clear", []):
        names(c["a"], c["b"]); skip.add(frozenset((c["a"], c["b"])))
        v = over(S[c["a"]], S[c["b"]]); g = 0 if v > 1e-3 else gap(S[c["a"]], S[c["b"]])
        tol = sum(J["parts"][k].get("tol", 0) / 2 for k in (c["a"], c["b"])) + err
        label = f"{c['a']} to {c['b']}"
        if v > 1e-3: R.add("FAIL", "overlap", f"{label}: {v:.2f} mm3 inside each other")
        elif g < c.get("min", 0) - 5e-3: R.add("FAIL", "too close", f"{label}: {g:.3f} mm, wanted at least {c['min']}")
        elif g <= tol and not c.get("tested"): R.add("FAIL", "gap is a guess", f"{label}: {g:.3f} mm, but the print and the hardware can be off by {tol:.2f}, so it may bind. Open it, or change the design so that this gap doesn't matter")
        elif bad := (not c.get("tested") and worst_ok(c["a"], c["b"]) and squeezed(FAT[c["a"]], FAT[c["b"]], c.get("permanent"))):
            R.add("FAIL", "binds on a fat print", f"{label}: {g:.3f} mm as drawn, but {bad} at the large end of print error")
        elif "max" in c and g > c["max"] + 5e-3: R.add("WARN", "sloppy", f"{label}: {g:.3f} mm, wanted at most {c['max']}")
        else: R.add("NOTE", "clear", f"{label}: {g:.3f} mm at the closest point" + (f", {gap(FAT[c['a']], FAT[c['b']]):.3f} fat, {gap(THIN[c['a']], THIN[c['b']]):.3f} thin" if worst_ok(c["a"], c["b"]) else ""))
    for a, b in J.get("touch", []):
        names(a, b); skip.add(frozenset((a, b)))
        v = over(S[a], S[b]); g = gap(S[a], S[b])
        if v > 0.05: R.add("FAIL", "overlap", f"{a} and {b}: {v:.2f} mm3 inside each other")
        elif g > 0.05: R.add("FAIL", "not touching", f"{a} and {b} are {g:.3f} mm apart")
    for a, b in itertools.combinations(S, 2):
        if frozenset((a, b)) not in skip:
            v = over(S[a], S[b])
            if v > 0.01: R.add("FAIL", "overlap", f"{a} and {b}: {v:.2f} mm3 inside each other")

    if err < 0.1: R.add("WARN", "optimistic", f"print_error is {err}; use 0.1 or more unless this printer has been measured")
    for p in J.get("press", []):
        sq = p["part"] - p["hole"]; tol = err + p.get("part_tol", 0.05); lo, hi = sq - tol, sq + tol
        text = f"{p['name']}: squeeze {sq:.2f} mm, really {lo:.2f} to {hi:.2f}"
        if sq <= 0: R.add("FAIL", "no grip", f"{text}; the hole is not smaller than the part")
        elif lo <= 0: R.add("FAIL", "grip is a guess", f"{text}, so it can come out loose. Hold it by shape instead (a cap, a lip, a slot or a screw)")
        elif hi > p.get("max", 0.45): R.add("WARN", "may split", f"{text}; over {p.get('max', 0.45)} mm can crack the wall or refuse to go in")
        elif not p.get("tested"): R.add("WARN", "friction only", text + ". It grips on paper, but plastic relaxes and friction varies, so give it a shape to hold it as well")
        else: R.add("NOTE", "press", f"{text}, and seen to work: {p['tested']}")
    LIMIT = {"PLA": (1.5, 1.0), "PETG": (2.5, 1.5), "ABS": (2.5, 1.5), "ASA": (2.5, 1.5), "PA": (3.5, 2.5)}  # % strain: a few times, often
    for p in J.get("snaps", []):
        mat = p.get("material", "PLA").upper()
        if mat not in LIMIT: sys.exit(f"snap material must be one of {sorted(LIMIT)}")
        lim = LIMIT[mat][bool(p.get("often"))]; bend = p["hook"] + err; strain = 150 * (p["thick"] + err) * bend / p["length"] ** 2; grip = p["hook"] - p.get("gap", 0.2) - 2 * err
        text = f"{p['name']}: up to {strain:.1f}% strain (limit {lim}% for {mat}), at least {grip:.2f} mm of hook left"
        if p.get("tested"): R.add("NOTE", "snap", f"{text}, and seen to work: {p['tested']}")
        elif strain > lim: R.add("FAIL", "snap breaks", text + ". Make the arm longer or thinner, or the hook smaller")
        elif grip < 0.2: R.add("FAIL", "snap lets go", text + ". Deepen the hook or take out sideways play")
        else: R.add("NOTE", "snap", text)

    def travel(m, part, others, home=(), measure=False):
        """(worst collision, closest approach, steps). home: pairs that touch when seated, whose seated overlap is allowed."""
        if "degrees" in m:
            a0, a1 = m["degrees"]; steps = np.linspace(a0, a1, max(2, int(abs(a1 - a0) / m.get("step", 2)) + 1))
            poses = [(f"{t:.0f} deg", spin(part, m["axis"], m.get("about", [0, 0, 0]), t)) for t in steps]
        else:
            off = np.array(m.get("from", m.get("to")), float); n = max(2, int(np.linalg.norm(off) / m.get("step", 0.25)) + 1)
            poses = [(f"{np.round(off * t, 2).tolist()}", part.translate((off * t).tolist())) for t in np.linspace(1, 0, n)]
        near = (9e9, "", ""); hit = None; free = {k: over(part, o) if k in home else 0 for k, o in others}
        for label, pose in poses:
            for k, o in others:
                v = over(pose, o) - free[k]
                if v > 0.02 and (hit is None or v > hit[0]): hit = (v, k, f"{label} ({spot(pose, o)})")
                if measure and v <= 0.02:
                    g = gap(pose, o)
                    if g < near[0]: near = (g, k, label)
        return hit, near, len(poses)

    for m in J.get("moves", []):
        names(m["part"], *m["against"]); k = m["part"]
        hit, near, n = travel(m, BIG[k], [(o, S[o]) for o in m["against"]], measure=True)
        if hit: R.add("FAIL", "blocked", f"{m['name']}: hits {hit[1]} by {hit[0]:.2f} mm3 at {hit[2]}"); continue
        fat = worst_ok(k, *m["against"])
        if fat and not m.get("tested"):
            hit, close, _ = travel(m, FAT[k], [(o, FAT[o]) for o in m["against"]], [o for o in m["against"] if frozenset((k, o)) in touching])
            if hit: R.add("FAIL", "binds on a fat print", f"{m['name']}: clear as drawn, but hits {hit[1]} by {hit[0]:.2f} mm3 at {hit[2]} at the large end of print error"); continue
        if near[0] < m.get("min", 0): R.add("WARN", "tight path", f"{m['name']}: only {near[0]:.3f} mm from {near[1]} at {near[2]}, wanted {m['min']}")
        elif near[0] > 2: R.add("WARN", "proves nothing", f"{m['name']}: never comes within 2 mm of {', '.join(m['against'])}, so this could hardly fail; check the path and the parts it should pass")
        else: R.add("NOTE", "moves", f"{m['name']}: clear in {n} positions, closest {near[0]:.3f} mm" + (", clear on a fat print too" if fat else ""))
    for h in J.get("hold", []):
        names(h["part"], *h["against"]); k = h["part"]
        stuck = [o for o in h["against"] if over(S[k], S[o]) > 0.05]
        if stuck: R.add("FAIL", "proves nothing", f"{h['name']}: {k} already overlaps {', '.join(stuck)} before it moves, so it would count as held whatever the shape"); continue
        hit, _, _ = travel(h, S[k], [(o, S[o]) for o in h["against"]])
        if not hit: R.add("FAIL", "not held", f"{h['name']}: nothing stops it on that path"); continue
        if worst_ok(k, *h["against"]) and not travel(h, THIN[k], [(o, THIN[o]) for o in h["against"]])[0]:
            R.add("FAIL", "slips out of a thin print", f"{h['name']}: {hit[1]} blocks it as drawn, but not at the small end of print error"); continue
        R.add("NOTE", "held", f"{h['name']}: {hit[1]} blocks it")
    R.show(os.path.basename(path), limit=20)
    remember([os.path.join(folder, p["file"]) for p in J["parts"].values() if "file" in p], R.worst())
    finish({path: R})


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"): print(__doc__); sys.exit(0 if len(sys.argv) == 2 else 2)
    main(sys.argv[1])
