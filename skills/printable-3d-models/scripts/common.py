"""Shared helpers: loading meshes, cutting them into layers, printing findings."""
import hashlib, json, os, sys
import numpy as np
import trimesh
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union

# Usable X, Y, Z in mm. Check the maker's page for a printer that is not listed, or pass --bed.
BEDS = {
    "X2D": (256, 256, 256), "H2D": (325, 320, 320), "H2S": (340, 320, 340), "H2C": (330, 320, 320),
    "X1C": (256, 256, 256), "P1S": (256, 256, 256), "P2S": (256, 256, 256), "A1": (256, 256, 256),
    "A1MINI": (180, 180, 180), "MK4S": (250, 210, 220), "COREONE": (250, 220, 270),
    "MINI": (180, 180, 180), "ENDER3": (220, 220, 250),
}


def load(path):
    """One Trimesh in mm, vertices merged. 3MF units are converted; STL has none, so mm is assumed."""
    scene = trimesh.load_scene(path)
    if str(path).lower().endswith(".3mf") and scene.units and scene.units not in ("millimeter", "mm"):
        scene = scene.convert_units("mm")
    mesh = scene.to_geometry() if hasattr(scene, "to_geometry") else scene.dump(concatenate=True)
    if not isinstance(mesh, trimesh.Trimesh) or not len(mesh.faces):
        sys.exit(f"{path}: no triangles found")
    mesh.merge_vertices()
    keep = (np.diff(np.sort(mesh.faces, axis=1), axis=1) > 0).all(axis=1)  # triangles that collapsed to a line, common at the poles of spheres
    if not keep.all(): mesh.update_faces(keep)
    return mesh


def polys(geom):
    """Every Polygon in a shapely result, ignoring lines and points."""
    if geom is None or geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom]
    return [p for g in getattr(geom, "geoms", []) for p in polys(g)]


def section(mesh, z):
    """Solid area of the mesh at height z, in the mesh's own X and Y."""
    lines = trimesh.intersections.mesh_plane(mesh, [0, 0, 1], [0, 0, z])
    if not len(lines):
        return MultiPolygon()
    # neighbouring triangles give the same point with a tiny difference; pair them up, or outlines stay open and vanish
    pts = lines[:, :, :2].reshape(-1, 2); pairs = cKDTree(pts).query_pairs(2e-5, output_type="ndarray")
    n = len(pts); _, group = connected_components(coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(n, n)), directed=False)
    _, first = np.unique(group, return_index=True)
    segs = pts[first][group].reshape(-1, 2, 2)
    segs = segs[np.any(segs[:, 0] != segs[:, 1], axis=1)]
    path = trimesh.load_path(segs)
    rings = [Polygon(d) for d in path.discrete if len(d) >= 4 and np.allclose(d[0], d[-1])]
    rings = sorted((r if r.is_valid else r.buffer(0) for r in rings), key=lambda r: -r.area)
    out = MultiPolygon()
    for r in rings:  # nested outlines alternate between solid and hole
        out = out.symmetric_difference(r)
    return out if out.is_valid else out.buffer(0)


def layers(mesh, h, first=None):
    """[(z_top, area)] cut at mid-layer, the way a slicer does it. Expects the part to sit on z=0."""
    first = first or h
    top, out, lo = mesh.bounds[1][2], [], 0.0
    while lo < top - h * 0.25:
        hi = lo + (first if not out else h)
        # the nudge keeps the cut off faces that lie exactly at mid-layer, such as z=1.3 with 0.2 mm layers
        out.append((hi, section(mesh, min((lo + hi) / 2 + 0.0037, top - 1e-4))))
        lo = hi
    return out


def on_bed(mesh):
    m = mesh.copy()
    m.apply_translation([0, 0, -m.bounds[0][2]])
    return m


def prism(d, h, n=128, center=False):
    """Manifold cylinder, or a hexagon with n=6. A circle of diameter d fits exactly inside its flats."""
    import manifold3d as m3
    t = (np.arange(n) + 0.5) * 2 * np.pi / n; r = d / 2 / np.cos(np.pi / n); z0 = -h / 2 if center else 0.0
    ring = np.c_[r * np.cos(t), r * np.sin(t)]
    return m3.Manifold.hull_points(np.r_[np.c_[ring, np.full(n, z0)], np.c_[ring, np.full(n, z0 + h)]])


def reach(region, support):
    """Furthest that any point of region lies from support."""
    if support.is_empty:
        return float("inf")
    pts = np.concatenate([np.asarray(r.segmentize(0.5).coords) for p in polys(region) for r in (p.exterior, *p.interiors)])
    return float(shapely.distance(shapely.points(pts), support).max())


class Report:
    """Collects findings. The same fault on neighbouring layers becomes one line."""
    ORDER = {"FAIL": 0, "WARN": 1, "NOTE": 2}

    def __init__(self):
        self.items = []

    def add(self, level, kind, text, at=None, z=None, size=0.0, mid=None):
        mid = at if mid is None else mid  # what neighbouring layers are matched on
        if at is not None and z is not None:
            for i in self.items:
                if i["kind"] == kind and i["z"] and -0.01 <= z - i["z"][1] <= 0.7 and np.hypot(*np.subtract(mid, i["mid"])) < 3:
                    i["z"][1] = z; i["mid"] = mid
                    if (self.ORDER[level], -size) < (self.ORDER[i["level"]], -i["size"]):
                        i.update(level=level, text=text, size=size, at=[round(float(a), 1) for a in at])
                    return
        self.items.append(dict(mid=mid, level=level, kind=kind, text=text, size=float(size),
                               at=None if at is None else [round(float(a), 1) for a in at],
                               z=None if z is None else [float(z), float(z)]))

    def worst(self):
        lv = [i["level"] for i in self.items]
        return "FAIL" if "FAIL" in lv else "WARN" if "WARN" in lv else "PASS"

    def show(self, title, limit=4):
        print(f"== {title}: {self.worst()}")
        seen = {}
        for i in sorted(self.items, key=lambda i: (self.ORDER[i["level"]], i["kind"], -i["size"])):
            k = (i["level"], i["kind"]); seen[k] = seen.get(k, 0) + 1
            if seen[k] > limit:
                continue
            where = ""
            if i["at"]:
                where = f"  [x {i['at'][0]}, y {i['at'][1]}, z {i['z'][0]:.2f}" + (f" to {i['z'][1]:.2f}" if i["z"][1] > i["z"][0] else "") + "]"
            print(f"  {i['level']}  {i['kind']}: {i['text']}{where}")
        for (lv, k), n in seen.items():
            if n > limit:
                print(f"  {lv}  {k}: and {n - limit} more like this")


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def remember(files, result):
    """Notes that this script checked these exact files, for lock_checks.py final."""
    me = os.path.basename(sys.argv[0])
    for f in files:
        log = os.path.join(os.path.dirname(os.path.abspath(f)), "checks.runs.json")
        try:
            J = json.load(open(log)) if os.path.exists(log) else {}
            J.setdefault(os.path.basename(f), {})[me] = {"sha": sha(f), "result": result}
            json.dump(J, open(log, "w"), indent=1)
        except (OSError, ValueError): print(f"  couldn't write {log}, so lock_checks.py final won't see this run")


def finish(reports, path=None):
    for f, r in reports.items(): remember([f], r.worst())
    if path:
        json.dump({k: dict(result=r.worst(), findings=[{a: b for a, b in i.items() if a != 'mid'} for i in r.items]) for k, r in reports.items()}, open(path, "w"), indent=1)
    sys.exit(1 if any(r.worst() == "FAIL" for r in reports.values()) else 0)
