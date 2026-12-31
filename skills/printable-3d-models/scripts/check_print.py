#!/usr/bin/env python3
"""Will this mesh print, in the orientation it is saved in? Checks geometry only; slice_check.py runs the slicer.

  python3 check_print.py part.stl [more.stl ...] --printer X2D
  python3 check_print.py part.stl --printer X2D --expect spec.json

spec.json holds what the design should measure, written BEFORE modelling, keyed by file name:
  {"part.stl": {"size": [40, 30, 6], "tol": 0.05, "bodies": 1, "volume": [5000, 7500],
                "holes": [{"at": [12, 0], "z": 3, "d": 5.2}]}}
"size" is X, Y, Z in mm. A hole's "at" is measured in the file's own X and Y, and "z" from the bed.

FAIL means fix it. WARN means look at it and either fix it or be able to say why it is fine.
Exit code is 1 if anything failed.
"""
import argparse, json, math, os
import numpy as np
from shapely.affinity import rotate
from shapely.geometry import LineString, MultiPoint, Point
from common import *
from lock_checks import looser, report


def cen(p):
    return p.centroid.coords[0]


def bridge(region, support, step=0.6):
    """(is it held at both ends, span) using the best direction to run straight lines across region."""
    near = support.buffer(0.12)
    best = (0.0, 0.0)
    for ang in range(0, 180, 15):
        r, n = rotate(region, ang, origin=(0, 0)), rotate(near, ang, origin=(0, 0))
        x0, y0, x1, y1 = r.bounds
        good = total = span = 0.0
        for y in np.arange(y0 + min(step, y1 - y0) / 2, y1, step):
            cut = r.intersection(LineString([(x0 - 1, y), (x1 + 1, y)]))
            for s in getattr(cut, "geoms", [cut]):
                if s.geom_type != "LineString" or s.length < 0.05:
                    continue
                a, b = Point(s.coords[0]), Point(s.coords[-1])
                total += s.length
                if n.distance(a) < 0.05 and n.distance(b) < 0.05:
                    good += s.length; span = max(span, s.length)
        frac = good / total if total else 0
        if frac > best[0] + 0.02 or (abs(frac - best[0]) <= 0.02 and span < best[1]):
            best = (frac, span)
    return best[0] > 0.93, best[1]


def cast(mesh, start, way):
    """First hit of each ray: points, ray numbers, triangles. Safe when nothing is hit."""
    if not len(start): return np.zeros((0, 3)), np.zeros(0, int), np.zeros(0, int)
    hit, ray, tri = mesh.ray.intersects_location(start, way, multiple_hits=False)
    return np.reshape(hit, (-1, 3)), np.asarray(ray, int), np.asarray(tri, int)


def width(p):
    """Widest circle that fits in p. For a long thin strip that is its width."""
    return 2 * shapely.maximum_inscribed_circle(p, tolerance=0.01).length


def narrow(area, w):
    """Parts of area narrower than w. Mitred offsets put square corners back, so corners don't count."""
    r = w / 2 - 0.01
    opened = area.buffer(-r, join_style="mitre", mitre_limit=8).buffer(r + 0.003, join_style="mitre", mitre_limit=8)
    out = []
    for p in polys(area.difference(opened)):
        if p.area > 0.12:
            t = width(p)
            if t > 0.02 and p.length / 2 > 2.5 * t:
                out.append((p, t))
    return out


def check(path, a, spec):
    R = Report()
    mesh = load(path)
    size = mesh.extents
    print(f"\n{os.path.basename(path)}: {size[0]:.2f} x {size[1]:.2f} x {size[2]:.2f} mm, {len(mesh.faces)} triangles")

    # --- the file itself
    if size.max() < 4:
        R.add("FAIL", "units", f"largest side is {size.max():.3f} mm, so this was probably exported in metres or inches")
    if any(s > b + 1e-3 for s, b in zip(size, a.bed)) and not (size[1] <= a.bed[0] and size[0] <= a.bed[1] and size[2] <= a.bed[2]):
        R.add("FAIL", "bed size", f"does not fit in {a.bed[0]} x {a.bed[1]} x {a.bed[2]} mm in this orientation")
    if not mesh.is_watertight:
        edges = trimesh.grouping.group_rows(mesh.edges_sorted, require_count=1)
        R.add("FAIL", "open mesh", f"not watertight, {len(edges)} open edges")
    elif not mesh.is_winding_consistent or mesh.volume <= 0:
        R.add("FAIL", "normals", "faces point the wrong way")
    if abs(mesh.bounds[0][2]) > 0.01:
        R.add("WARN", "off the bed", f"lowest point is z={mesh.bounds[0][2]:.3f}; save print files sitting on z=0")
    mesh = on_bed(mesh)
    bodies = mesh.split(only_watertight=False)
    solid = [b for b in bodies if b.volume > 0]
    voids = [b for b in bodies if b.is_watertight and b.volume < 0]
    want = spec.get("bodies", a.bodies)
    if want is not None and len(solid) != want:
        R.add("FAIL", "bodies", f"{len(solid)} separate bodies, expected {want}: " + ", ".join(
            f"{b.volume:.1f} mm3 at {np.round(b.centroid, 1).tolist()}" for b in solid[:6]))
    elif want is None and len(solid) > 1:
        R.add("WARN", "bodies", f"{len(solid)} separate bodies; pass --bodies {len(solid)} if that is intended")
    for v in voids:
        R.add("NOTE", "sealed cavity", f"{-v.volume:.1f} mm3 at {np.round(v.centroid, 1).tolist()}: prints on FDM, traps resin on SLA, and nothing can be put in without a pause")
    if len(solid) > 1 and mesh.is_watertight:
        import manifold3d as m3
        ms = [m3.Manifold(m3.Mesh(np.asarray(b.vertices, np.float32), np.asarray(b.faces, np.uint32))) for b in solid]
        lost = sum(m.volume() for m in ms) - m3.Manifold.batch_boolean(ms, m3.OpType.Add).volume()
        if lost > 0.05:
            R.add("FAIL", "overlapping bodies", f"{lost:.2f} mm3 is inside two bodies at once; union them, or move them apart")

    # --- what the design was meant to measure
    if "size" in spec:
        tol = spec.get("tol", 0.05)
        for ax, got, exp in zip("XYZ", size, spec["size"]):
            if exp is not None and abs(got - exp) > tol:
                R.add("FAIL", "size", f"{ax} is {got:.3f} mm, the spec says {exp}")
    if "volume" in spec and not spec["volume"][0] <= mesh.volume <= spec["volume"][1]:
        R.add("FAIL", "volume", f"{mesh.volume:.1f} mm3, the spec says {spec['volume']}")
    for h in spec.get("holes", []):
        s, p = section(mesh, h["z"]), Point(h["at"])
        ring = [q for poly in polys(s) for q in map(Polygon, poly.interiors) if q.contains(p)]
        if s.contains(p) or not ring:
            R.add("FAIL", "hole", f"no hole at {h['at']}, z {h['z']}")
        else:
            d = 2 * Polygon(ring[0]).exterior.distance(p)
            if abs(d - h["d"]) > h.get("tol", 0.06):
                R.add("FAIL", "hole", f"hole at {h['at']} admits a {d:.2f} mm circle, the spec says {h['d']}")

    # --- layer by layer
    L = layers(mesh, a.layer)
    if not L:
        R.add("FAIL", "layers", "nothing to print"); return R
    allow = a.layer * math.tan(math.radians(a.overhang))
    prev = None
    for n, (z, area) in enumerate(L):
        if area.is_empty:
            R.add("FAIL", "empty layer", "the part is cut in two by a horizontal gap", (0, 0), z); prev = area; continue
        for p, w in narrow(area, a.min_wall):
            c = p.representative_point().coords[0]
            if w < a.line * 0.95:
                R.add("FAIL", "wall too thin", f"{w:.2f} mm wide, under one {a.line} mm line, so it may not print at all", c, z, 1 / w, cen(p))
            else:
                R.add("WARN", "thin wall", f"{w:.2f} mm wide, under {a.min_wall} mm", c, z, 1 / w, cen(p))
        g = a.min_gap / 2
        closed = area.buffer(g, join_style="mitre", mitre_limit=3).buffer(-g - 0.003, join_style="mitre", mitre_limit=3)
        for p in polys(closed.difference(area)):
            w = width(p)
            if p.area > 0.15 and p.length / 2 > 3 * w and w > 0.01:
                c = p.representative_point().coords[0]
                R.add("FAIL" if w < a.min_gap * 0.5 else "WARN", "narrow gap",
                      f"{w:.2f} mm wide; surfaces closer than about {a.min_gap} mm tend to fuse", c, z, 1 / w, cen(p))
        if n == 0:
            for p, w in narrow(area, a.line + 2 * a.foot):
                R.add("WARN", "first layer trim", f"{w:.2f} mm wide on the bed; the slicer trims about {a.foot} mm off each side of layer 1, so this may vanish and leave the layer above unsupported", p.representative_point().coords[0], z, 1 / w, cen(p))
        else:
            for p in polys(area):
                if not p.intersects(prev) or p.intersection(prev).area < 0.02:
                    lv = "WARN" if a.supports else "FAIL"
                    R.add(lv, "starts in mid-air", f"a {p.area:.1f} mm2 patch has nothing under it", p.representative_point().coords[0], z, p.area, cen(p))
            for u in polys(area.difference(prev.buffer(allow))):
                if u.buffer(-0.06).is_empty or not u.distance(prev) < 0.6 + allow:
                    continue
                mic = shapely.maximum_inscribed_circle(u, tolerance=0.05)  # a ceiling closed all round has its worst point in the middle
                d = max(reach(u, prev), Point(mic.coords[0]).distance(prev))
                if d <= a.line * 0.9:
                    if u.area > 1.0:
                        R.add("WARN", "steep overhang", f"slopes {math.degrees(math.atan2(d, a.layer)):.0f} deg from vertical, past {a.overhang}", u.representative_point().coords[0], z, d, cen(u))
                    continue
                full = area.difference(prev)
                u2 = next((q for q in polys(full) if q.intersects(u)), u)
                held, span = bridge(u2, prev)
                c = u.representative_point().coords[0]
                if held:
                    lv = "FAIL" if span > a.max_bridge * 2.5 else "WARN" if span > a.max_bridge else "NOTE"
                    if a.supports and lv == "FAIL": lv = "WARN"
                    R.add(lv, "bridge", f"spans {span:.1f} mm between two sides", c, z, span, cen(u))
                else:
                    lv = "FAIL" if d > a.max_ledge and not a.supports else "WARN"
                    R.add(lv, "unsupported ledge", f"sticks out {d:.2f} mm over nothing", c, z, d, cen(u))
        prev = area

    # --- staying on the bed
    foot = L[0][1]
    hull = MultiPoint([c for p in polys(foot) for c in p.exterior.coords]).convex_hull if not foot.is_empty else None
    if hull is None or foot.area < 1:
        R.add("FAIL", "bed contact", f"only {foot.area:.2f} mm2 touches the bed")
    else:
        com = Point(mesh.center_mass[:2])
        if not hull.contains(com):
            R.add("FAIL", "tips over", "its centre of mass is outside the footprint")
        rect = hull.minimum_rotated_rectangle
        side = min(np.hypot(*np.subtract(p, q)) for p, q in zip(rect.exterior.coords[:2], rect.exterior.coords[1:3])) if rect.geom_type == "Polygon" else 0.1
        if size[2] > 4 * side:
            R.add("WARN", "tall and narrow", f"{size[2]:.0f} mm tall on a base {side:.1f} mm wide; add a brim, lay it down, or widen the base")
        for b in solid:
            if len(solid) > 1:
                fa = section(b, a.layer / 2).area if b.bounds[0][2] < a.layer / 2 else 0
                if 0 < fa < 12:
                    R.add("WARN", "bed contact", f"one body grips the bed with only {fa:.1f} mm2; it may come loose", b.centroid[:2], 0.1)
        print(f"  bed contact {foot.area:.0f} mm2, volume {mesh.volume / 1000:.2f} cm3")

    # --- thin floors and roofs, measured straight up and down
    flat = np.where(np.abs(mesh.face_normals[:, 2]) > 0.95)[0]
    if len(flat) and mesh.is_watertight:
        rng = np.random.default_rng(0)
        pick = rng.choice(flat, min(1500, 4 * len(flat)), p=mesh.area_faces[flat] / mesh.area_faces[flat].sum())
        w = rng.dirichlet([1, 1, 1], len(pick))
        pts = np.einsum("ij,ijk->ik", w, mesh.triangles[pick])
        dirs = -mesh.face_normals[pick]
        hit, ray, tri = cast(mesh, pts + dirs * 1e-4, dirs)
        t = np.linalg.norm(hit - pts[ray], axis=1)
        t[np.abs(mesh.face_normals[tri][:, 2]) < 0.9] = np.inf  # the rim of a slope is not a thin floor
        planes = {}
        for j in np.where(t < a.min_floor - 0.01)[0]:
            p = pts[ray[j]]
            k = (round(min(p[2], hit[j][2]), 1), round(t[j], 1))
            planes.setdefault(k, []).append((t[j], p))
        for (z0, _), v in sorted(planes.items()):
            th, p = min(v, key=lambda q: q[0])
            if len(v) > 1:
                small = max(np.ptp([q[1][:2] for q in v], axis=0)) < 7 and th > a.layer * 0.9
                R.add("FAIL" if th < a.layer * 1.5 - 1e-3 and not small else "WARN", "thin floor or roof", f"{th:.2f} mm, about {th / a.layer:.1f} layers" + ("; small, so fine if it is a skin meant to be pierced" if small else ""), p[:2], z0, 1 / max(th, 1e-3))
        # and thin air: a face printed just above another one bonds to it
        out = mesh.face_normals[pick]; down = out[:, 2] < 0
        hit, ray, tri = cast(mesh, pts[down] + out[down] * 1e-4, out[down])
        air = np.linalg.norm(hit - pts[down][ray], axis=1)
        low = np.where((air < 2 * a.layer - 0.01) & (np.abs(mesh.face_normals[tri][:, 2]) > 0.9))[0]
        for z0 in sorted({round(hit[j][2], 1) for j in low}):
            j = min((j for j in low if round(hit[j][2], 1) == z0), key=lambda j: air[j])
            level = abs(out[down][ray[j]][2]) > 0.999 and abs(mesh.face_normals[tri[j]][2]) > 0.999  # curved shapes that melt into each other leave a harmless wedge
            R.add("FAIL" if air[j] < a.layer * 0.9 and level else "WARN", "thin horizontal gap", f"{air[j]:.2f} mm of air under a {'flat' if level else 'curved'} face; under two layers it tends to bond" + ("" if level else ", which is fine where the shapes are joined anyway"), hit[j][:2], z0)
    return R


if __name__ == "__main__":
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    P.add_argument("files", nargs="+")
    P.add_argument("--printer", help=", ".join(BEDS)); P.add_argument("--bed", type=float, nargs=3)
    P.add_argument("--expect"); P.add_argument("--bodies", type=int); P.add_argument("--json")
    P.add_argument("--layer", type=float, default=0.2)
    P.add_argument("--line", type=float, default=0.42, help="line width; about nozzle x 1.05")
    P.add_argument("--min-wall", type=float, default=0.8, help="two lines")
    P.add_argument("--min-floor", type=float, default=0.6, help="three layers")
    P.add_argument("--min-gap", type=float, default=0.3, help="between surfaces printed side by side")
    P.add_argument("--overhang", type=float, default=50, help="degrees from vertical")
    P.add_argument("--max-bridge", type=float, default=10)
    P.add_argument("--max-ledge", type=float, default=0.8)
    P.add_argument("--foot", type=float, default=0.15, help="first-layer trim per side in the slicer profile")
    P.add_argument("--supports", action="store_true", help="supports will be on, so overhangs only warn")
    a = P.parse_args()
    if not a.bed:
        key = (a.printer or "").upper().replace(" ", "").replace("-", "").replace("BAMBULAB", "")
        if a.printer and key not in BEDS:
            P.error(f"unknown printer {a.printer!r}; pass --bed X Y Z")
        a.bed = BEDS.get(key, (220, 220, 220))
        if not a.printer: print("No printer given: checking against 220 x 220 x 220 mm")
    spec = json.load(open(a.expect)) if a.expect else {}
    missing = [k for k in spec if k not in map(os.path.basename, a.files)]
    if missing: P.error(f"the spec names files that were not passed: {missing}")
    reports = {}
    for f in a.files:
        reports[f] = check(f, a, spec.get(os.path.basename(f), {}))
        looser(reports[f], P, a, lower=["min_wall", "min_floor", "min_gap", "foot"], higher=["overhang", "max_bridge", "max_ledge"])
        if a.expect and f == a.files[0]: report(reports[f], a.expect)
        reports[f].show(os.path.basename(f))
    finish(reports, a.json)
