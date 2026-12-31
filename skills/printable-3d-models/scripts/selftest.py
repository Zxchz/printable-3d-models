#!/usr/bin/env python3
"""Checks the checkers: small parts with one planted fault each, plus good parts that must pass.
Run it after changing a script or when a new library version misbehaves:  python3 selftest.py [--slice]"""
import json, os, subprocess, sys, tempfile
import numpy as np, trimesh
from trimesh.boolean import difference, union
from common import prism

HERE = os.path.dirname(os.path.abspath(__file__))


def box(x, y, z, at=(0, 0, 0)):
    m = trimesh.creation.box([x, y, z]); m.apply_translation([at[0], at[1], at[2] + z / 2]); return m


def rod(d, h, at=(0, 0, 0)):
    m = prism(d, h).translate(list(at)).to_mesh(); return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts))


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


run = lambda *c: (lambda r: r.stdout + r.stderr)(subprocess.run([sys.executable, *c], capture_output=True, text=True))
with tempfile.TemporaryDirectory() as d:
    for n, (m, extra, want) in PARTS.items():
        m.export(f"{d}/{n}.stl"); judge(n, run(f"{HERE}/check_print.py", f"{d}/{n}.stl", "--printer", "X2D", *extra), want)
    difference([rod(30, 4), union([rod(5.3, 2.3, (12, 0, 1)), box(20, 5.3, 2.3, (22, 0, 1))])]).export(f"{d}/open-slot.stl")
    J = {"parts": {"tray": {"file": "open-slot.stl"}, "magnet": {"disc": [5, 2], "at": [12, 0, 2.0], "tol": 0.1}}, "touch": [["tray", "magnet"]],
         "press": [{"name": "ribs", "hole": 4.91, "part": 5}], "hold": [{"name": "stays in", "part": "magnet", "to": [12, 0, 0], "against": ["tray"]}],
         "moves": [{"name": "down through the roof", "part": "magnet", "from": [0, 0, 6], "against": ["tray"]}]}
    json.dump(J, open(f"{d}/a.json", "w")); out = run(f"{HERE}/check_assembly.py", f"{d}/a.json")
    for want in ("FAIL  not held", "FAIL  grip is a guess", "FAIL  blocked"): judge("open slot", out, want)
    J = {"parts": {"a": {"disc": [20, 5], "at": [0, 0, 2.5]}, "b": {"disc": [20, 5], "at": [0, 0, 7.6]}}, "clear": [{"a": "a", "b": "b", "min": 0.05, "permanent": True}]}
    json.dump(J, open(f"{d}/b.json", "w")); out = run(f"{HERE}/check_assembly.py", f"{d}/b.json")
    for want in ("FAIL  gap is a guess", "FAIL  permanent and untested"): judge("0.1 play", out, want)
    if "--slice" in sys.argv:
        run(f"{HERE}/slice_check.py", f"{d}/tray.stl", "--keep", f"{d}/k")
        judge("pause", run(f"{HERE}/add_pause.py", f"{d}/k/tray.sliced.3mf", "--open-until", "4", "-o", f"{d}/p.3mf"), "PASS: stops after the layer that ends at 4.0")
        washer.export(f"{d}/washer.stl")
        for n, want in SLICED.items(): judge("slice " + n, run(f"{HERE}/slice_check.py", f"{d}/{n}.stl"), want)
print("all good" if not bad else f"{bad} wrong"); sys.exit(bool(bad))
