#!/usr/bin/env python3
"""Checks the checkers: small parts with one planted fault each, plus good parts that must pass.
Run it after changing a script or when a new library version misbehaves:  python3 selftest.py [--slice]"""
import json, os, subprocess, sys, tempfile
import numpy as np, trimesh
from trimesh.boolean import difference, union
from common import prism, section

HERE = os.path.dirname(os.path.abspath(__file__))


def box(x, y, z, at=(0, 0, 0)):
    m = trimesh.creation.box([x, y, z]); m.apply_translation([at[0], at[1], at[2] + z / 2]); return m


def rod(d, h, at=(0, 0, 0)):
    m = prism(d, h).translate(list(at)).to_mesh(); return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts))


def ball(r, at):
    m = trimesh.creation.icosphere(subdivisions=4, radius=r); m.apply_translation(at); return m


both = trimesh.util.concatenate
hole = box(20, 20, 20); hole.update_faces(np.arange(12) != 3)
washer = union([difference([rod(17, 1.4), rod(13, 4, (0, 0, -1))])] + [rod(.7, 1.4, (6.55 * np.cos(t), 6.55 * np.sin(t), 0)) for t in np.arange(6) * np.pi / 3])
PARTS = {  # name: (mesh, extra arguments, text the report must contain, or None if it must pass)
    "plate": (difference([box(40, 30, 6), rod(5.2, 8, (0, 0, -1))]), [], None),
    "tray": (difference([box(30, 30, 20), box(26, 26, 20, (0, 0, 2))]), [], None),
    "short-bridge": (union([box(5, 20, 15, (-6.5, 0, 0)), box(5, 20, 15, (6.5, 0, 0)), box(18, 20, 2, (0, 0, 15))]), [], None),
    "joint-0.35": (both([difference([rod(20, 10), rod(10.7, 12, (0, 0, -1))]), rod(10, 10)]), ["--bodies", "2"], None),
    "joint-0.1": (both([difference([rod(20, 10), rod(10.2, 12, (0, 0, -1))]), rod(10, 10)]), ["--bodies", "2"], "FAIL  narrow gap"),
    "flat-gap": (union([box(20, 20, 5), box(20, 4, 10, (0, 8, 0)), box(20, 20, 4.8, (0, 0, 5.2))]), [], "thin horizontal gap"),
    "floating": (both([box(20, 20, 5), box(5, 5, 5, (0, 0, 10))]), [], "FAIL  starts in mid-air"),
    "ledge": (union([box(6, 20, 20), box(30, 20, 3, (0, 0, 20))]), [], "FAIL  unsupported ledge"),
    "nut-roof": (difference([box(16, 16, 8), rod(3.4, 10, (0, 0, -1)), rod(6, 3.8, (0, 0, -1))]), [], "FAIL  unsupported ledge"),
    "nut-roof-closed": (difference([box(16, 16, 8), rod(3.4, 10, (0, 0, 3)), rod(6, 3.8, (0, 0, -1))]), [], "skin meant to be pierced"),
    "long-bridge": (union([box(5, 20, 15, (-17.5, 0, 0)), box(5, 20, 15, (17.5, 0, 0)), box(40, 20, 2, (0, 0, 15))]), [], "FAIL  bridge"),
    "wall-0.3": (union([box(30, 30, 2), box(30, .3, 15, (0, 0, 2))]), [], "FAIL  wall too thin"),
    "roof-0.3": (difference([box(20, 20, 10), box(16, 16, 8.7, (0, 0, 1))]), [], "thin floor or roof"),
    "open": (hole, [], "FAIL  open mesh"),
    "metres": (box(.04, .03, .006), [], "FAIL  units"),
    "overlap": (both([box(10, 10, 10), box(10, 10, 10, (5, 0, 0))]), ["--bodies", "2"], "FAIL  overlapping bodies"),
    "figure": (union([box(24, 16, 6), ball(6, (0, 0, 11.4))]), [], None),
    "tall": (box(4, 4, 60), [], "tall and narrow"),
    "too-big": (box(300, 20, 5), [], "FAIL  bed size"),
}
SLICED = {"plate": None, "tray": None, "wall-0.3": "FAIL  top missing", "washer": "first layer loses detail"}
bad = 0


def judge(name, out, want):
    global bad
    ok = (": PASS" in out) if want is None else (want in out)
    bad += not ok
    print("ok  " if ok else "BAD ", name, "->", want or "passes")
    if not ok: print(out)


# outlines must close at every height, also where rounding pulls the two ends of a cut apart
lost = [(y, z) for y in (10.5, 11.5, 13.5, 29.5) for z in np.arange(.1037, 2, .2) if section(box(10, y, 2), z).area < 9 * y]
judge("40 cuts", f"lost {len(lost)}", "lost 0")

run = lambda *c: (lambda r: r.stdout + r.stderr)(subprocess.run([sys.executable, *c], capture_output=True, text=True))
with tempfile.TemporaryDirectory() as d:
    os.environ["PRINTABLE_LOCKS"] = f"{d}/locks"
    for n, (m, extra, want) in PARTS.items():
        m.export(f"{d}/{n}.stl"); judge(n, run(f"{HERE}/check_print.py", f"{d}/{n}.stl", "--printer", "X2D", *extra), want)
    difference([rod(30, 4), union([rod(5.3, 2.3, (12, 0, 1)), box(20, 5.3, 2.3, (22, 0, 1))])]).export(f"{d}/open-slot.stl")
    J = {"parts": {"tray": {"file": "open-slot.stl"}, "magnet": {"disc": [5, 2], "at": [12, 0, 2.0], "tol": 0.1}}, "touch": [["tray", "magnet"]],
         "press": [{"name": "ribs", "hole": 4.91, "part": 5}], "hold": [{"name": "stays in", "part": "magnet", "to": [12, 0, 0], "against": ["tray"]}],
         "moves": [{"name": "down through the roof", "part": "magnet", "from": [0, 0, 6], "against": ["tray"]}]}
    json.dump(J, open(f"{d}/a.json", "w")); out = run(f"{HERE}/check_assembly.py", f"{d}/a.json")
    for want in ("FAIL  not held", "FAIL  grip is a guess", "FAIL  blocked"): judge("open slot", out, want)
    # targets that change after they were written down
    spec = lambda x, **k: json.dump({"plate.stl": dict(size=[x, 30, 6], **k)}, open(f"{d}/spec.json", "w"))
    pr = lambda *x: run(f"{HERE}/check_print.py", f"{d}/plate.stl", "--printer", "X2D", "--expect", f"{d}/spec.json", *x)
    spec(40); judge("spec as written", pr(), None)
    spec(41); judge("spec edited", pr(), "FAIL  check changed: spec.json, plate.stl > size: [40, 30, 6] -> [41, 30, 6]")
    spec(40, tol=5); judge("spec made sloppy", pr(), "FAIL  check changed")
    spec(40); judge("spec put back", pr(), None)
    spec(40, bodies=1); run(f"{HERE}/lock_checks.py", "accept", f"{d}/spec.json", "--reason", "one body was always meant"); out = pr()
    judge("change with a reason", out, "Reason given: one body was always meant")
    judge("looser limit", pr("--min-wall", "0.3"), "WARN  looser limit")
    def moved(at, to):
        json.dump({"parts": {"m": {"disc": [5, 2], "at": at}, "n": {"disc": [5, 2]}}, "moves": [{"name": "in", "part": "m", "from": to, "against": ["n"]}]}, open(f"{d}/m.json", "w"))
        return run(f"{HERE}/check_assembly.py", f"{d}/m.json")
    judge("assembly as written", moved([0, 0, 2.5], [0, 0, 9]), None); judge("part moved", moved([0, 0, 3], [0, 0, 9]), None)
    far = {"parts": {"m": {"disc": [5, 2], "at": [0, 0, 9]}, "n": {"disc": [5, 2]}}}
    for n, extra, want in (("sweep past nothing", {"moves": [{"name": "in", "part": "m", "from": [0, 0, 9], "against": ["n"]}]}, "WARN  proves nothing"),
                           ("hold that starts inside", {"parts": {"m": {"disc": [5.2, 2]}, "n": {"disc": [5, 2]}}, "clear": [{"a": "m", "b": "n"}], "hold": [{"name": "stays", "part": "m", "to": [0, 0, 9], "against": ["n"]}]}, "FAIL  proves nothing")):
        f = f"{d}/{n}.json"; json.dump({**far, **extra}, open(f, "w")); judge(n, run(f"{HERE}/check_assembly.py", f), want)
    os.remove(f"{d}/checks.lock.json"); judge("lock deleted", pr(), "WARN  check changed: the lock on spec.json was deleted")
    final = lambda: run(f"{HERE}/lock_checks.py", "final", f"{d}/plate.stl"); judge("final, not sliced", final(), "FAIL  plate.stl: slice_check.py never ran")
    judge("path shortened", moved([0, 0, 3], [0, 0, 1]), "FAIL  check changed: m.json, moves > in > from")
    open(f"{d}/slam.test.txt", "w").write("load 40 N at rim\n"); lk = lambda *x: run(f"{HERE}/lock_checks.py", *x, f"{d}/slam.test.txt"); lk("lock")
    open(f"{d}/slam.test.txt", "w").write("load 40 N at hub\n"); judge("load moved in another tool's test", lk("show"), "+load 40 N at hub")
    J = {"parts": {"a": {"disc": [20, 5], "at": [0, 0, 2.5]}, "b": {"disc": [20, 5], "at": [0, 0, 7.6]}}, "clear": [{"a": "a", "b": "b", "min": 0.05, "permanent": True}]}
    json.dump(J, open(f"{d}/b.json", "w")); out = run(f"{HERE}/check_assembly.py", f"{d}/b.json")
    judge("0.1 play", out, "FAIL  gap is a guess")
    arm = dict(name="hook", length=14, thick=1.6, hook=0.8, material="PETG", often=True)
    for n, snap, want in (("good snap", arm, None), ("short snap", dict(arm, length=8), "FAIL  snap breaks"), ("shallow snap", dict(arm, hook=0.5), "FAIL  snap lets go")):
        f = f"{d}/{n}.json"; json.dump({"parts": {}, "snaps": [snap]}, open(f, "w")); judge(n, run(f"{HERE}/check_assembly.py", f), want)
    if "--slice" in sys.argv:
        run(f"{HERE}/slice_check.py", f"{d}/tray.stl", "--keep", f"{d}/k")
        judge("pause", run(f"{HERE}/add_pause.py", f"{d}/k/tray.sliced.3mf", "--open-until", "4", "-o", f"{d}/p.3mf"), "PASS: stops after the layer that ends at 4.0")
        washer.export(f"{d}/washer.stl")
        for n, want in SLICED.items(): judge("slice " + n, run(f"{HERE}/slice_check.py", f"{d}/{n}.stl"), want)
        union([box(10, 10, 5, (-7, 0, 0)), box(10, 10, 5, (7, 0, 0)), box(6, .12, 5)]).export(f"{d}/thin-web.stl")
        for p in ("Bambu Lab P1S", "Bambu Lab A1 mini"): judge("slice on " + p, run(f"{HERE}/slice_check.py", f"{d}/plate.stl", "--printer", p), None)
        pr(); judge("final", final(), "2 of 2 checks passed on these exact files")
        keep = open(f"{d}/plate.stl", "rb").read(); box(40, 30, 6.2).export(f"{d}/plate.stl"); judge("final, edited since", final(), "ran on an older version"); open(f"{d}/plate.stl", "wb").write(keep)
        judge("setting lost", run("-c", f"import sys; sys.path.insert(0, {HERE!r}); sys.argv = ['x']; import slice_check as s, argparse; R = s.Report(); s.ignored(R, {{'wall_loops': '2'}}, argparse.Namespace(set=[]), {{'wall_loops': '4'}}); R.show('x')"), "FAIL  setting ignored: asked for wall_loops=4, the slicer used 2")
        vp = lambda *f: run(f"{HERE}/virtual_print.py", *f)
        for n, want in (("joint-0.35", None), ("joint-0.1", "FAIL  fuses together"), ("thin-web", "FAIL  falls apart")):
            judge("virtual " + n, vp(f"{d}/{n}.stl"), want)
        for hole_d, lip, want in ((6.4, 5, None), (6.2, 5, "FAIL  binds on a fat print"), (6.4, 5.92, "FAIL  slips out of a thin print")):
            difference([rod(16, 6), rod(hole_d, 6, (0, 0, 2))]).export(f"{d}/cup.stl"); difference([rod(16, 2), rod(lip, 4, (0, 0, -1))]).export(f"{d}/cap.stl")
            vp(f"{d}/cup.stl", f"{d}/cap.stl")
            J = {"parts": {"cup": {"file": "cup.stl"}, "cap": {"file": "cap.stl", "at": [0, 0, 6]}, "magnet": {"disc": [6, 3], "at": [0, 0, 3.75], "tol": 0.1}},
                 "touch": [["cup", "cap"]], "moves": [{"name": "drop in", "part": "magnet", "from": [0, 0, 8], "against": ["cup"]}],
                 "hold": [{"name": "cap keeps it", "part": "magnet", "to": [0, 0, 8], "against": ["cap"]}]}
            f = f"{d}/c{hole_d}-{lip}.json"; json.dump(J, open(f, "w")); judge(f"pocket {hole_d}, lip {lip}", run(f"{HERE}/check_assembly.py", f), want)
print("all good" if not bad else f"{bad} wrong"); sys.exit(bool(bad))
