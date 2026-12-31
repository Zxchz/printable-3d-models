#!/usr/bin/env python3
"""Slices each STL with the real Bambu Studio profiles, then compares the toolpaths with the model.

  python3 slice_check.py part.stl [more.stl ...] --printer "Bambu Lab X2D" --process "0.20mm Standard" \\
      --filament "Bambu PLA Basic" [--set wall_loops=4 ...] [--supports] [--picture layers.png --at 0.2 1.0 5.4]
  python3 slice_check.py --list "X2D"        profile names that contain this text

Finds: details the slicer dropped, holes and gaps it filled in, plastic laid over nothing, its own warnings,
time and grams. It also covers other makers' printers: add --vendor Prusa, Creality, Elegoo, ...

Why not call the slicer directly: from the command line it does NOT apply the settings that a profile inherits.
It slices with built-in defaults and says "Success". This script merges the whole chain first.
"""
import argparse, glob, json, math, os, re, shutil, signal, subprocess, sys, tempfile
import numpy as np
import shapely
from shapely.geometry import LineString, box
from common import *
from lock_checks import looser

DIR = os.environ.get("SLICER_DIR", os.path.expanduser("~/.cache/printable-3d-models/slicer"))
APP = os.environ.get("BAMBU_STUDIO", next((p for p in (f"{DIR}/run.sh",) if os.path.exists(p)), f"{DIR}/squashfs-root/AppRun"))
PROFILES = os.environ.get("BAMBU_PROFILES", f"{DIR}/squashfs-root/resources/profiles")
SKIP = {"Skirt", "Brim", "Prime tower", "Custom", "Support", "Support interface", "Support transition", "Undefined", "Flush", "Wipe tower"}


def merged(vendor, kind, name):
    """A profile with everything it inherits or includes written out."""
    path = {os.path.basename(p)[:-5]: p for p in glob.glob(f"{glob.escape(PROFILES)}/{vendor}/{kind}/**/*.json", recursive=True)}
    def one(n):
        d = json.load(open(path[n]))
        out = one(d["inherits"]) if d.get("inherits") else {}
        for inc in d.get("include", []):
            out.update({k: v for k, v in one(inc).items() if k not in ("name", "type", "from", "instantiation", "setting_id")})
        out.update(d)
        return out
    d = one(name)
    d.pop("include", None); d["inherits"] = ""
    return d


def pick(vendor, kind, want, printer=None):
    """Full profile name for a short one, e.g. 'Bambu PLA Basic' -> 'Bambu PLA Basic @BBL X2D 0.4 nozzle'."""
    names = [os.path.basename(p)[:-5] for p in glob.glob(f"{glob.escape(PROFILES)}/{vendor}/{kind}/**/*.json", recursive=True)]
    if want in names: return want
    hits = []
    for n in names:
        if n.split(" @")[0].lower() == want.lower():
            if printer is None or printer in merged(vendor, kind, n).get("compatible_printers", []):
                hits.append(n)
    if not hits:
        near = sorted(n for n in names if want.lower().split()[0] in n.lower() and "template" not in n)[:25]
        sys.exit(f"No {kind} profile called {want!r} for {printer or vendor}. Close names:\n  " + "\n  ".join(near))
    return sorted(hits, key=len)[0]


def run(stl, machine, process, filament, work, supports):
    files = []
    for n, d in (("machine", machine), ("process", process), ("filament", filament)):
        files.append(f"{work}/{n}.json"); json.dump(d, open(files[-1], "w"))
    out = f"{work}/out"; os.makedirs(out, exist_ok=True)
    r = subprocess.run([APP, "--load-settings", f"{files[0]};{files[1]}", "--load-filaments", files[2], "--ensure-on-bed", "--arrange", "0", "--orient", "0",
                        "--slice", "0", "--debug", "2", "--outputdir", out, "--export-3mf", "sliced.3mf", os.path.abspath(stl)],
                       capture_output=True, text=True, timeout=900)
    try: res = json.load(open(f"{out}/result.json"))
    except OSError: res = {"return_code": r.returncode, "error_string": (r.stdout + r.stderr)[-600:]}
    return res, f"{out}/plate_1.gcode"


def toolpaths(path):
    """{z: [(feature, width, [(x, y), ...]), ...]} and the settings that the slicer really used."""
    L, cfg = {}, {}
    x = y = 0.0; z = None; feat = ""; w = 0.42; line = []; absolute = False; e = 0.0
    def flush():
        nonlocal line
        if len(line) > 1 and z is not None: L.setdefault(z, []).append((feat, w, line))
        line = []
    for s in open(path, errors="replace"):
        if s[0] == ";":
            if s.startswith("; Z_HEIGHT:"): flush(); z = round(float(s[11:]), 3)
            elif s.startswith("; FEATURE:"): flush(); feat = s[10:].strip()
            elif s.startswith("; LINE_WIDTH:"): flush(); w = float(s[13:])
            elif " = " in s: k, v = s[2:].split(" = ", 1); cfg[k.strip()] = v.strip()
            continue
        c = s.split(";")[0].split()
        if not c: continue
        if c[0] == "M82": absolute = True
        elif c[0] == "M83": absolute = False
        elif c[0] == "G92" and "E0" in c: e = 0.0
        elif c[0] in ("G0", "G1", "G2", "G3"):
            m = {q[0]: float(q[1:]) for q in c[1:] if re.fullmatch(r"[XYZEIJ]-?\.?\d[\d.]*", q)}
            nx, ny = m.get("X", x), m.get("Y", y)
            de = m.get("E", 0.0)
            if absolute and "E" in m: de, e = m["E"] - e, m["E"]
            if de > 0 and (nx, ny) != (x, y) or (de > 0 and "I" in m):
                if not line: line = [(x, y)]
                if c[0] in ("G2", "G3"):
                    cx, cy = x + m.get("I", 0), y + m.get("J", 0)
                    a0, a1, r = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx), math.hypot(x - cx, y - cy)
                    if c[0] == "G3" and a1 <= a0 + 1e-9: a1 += 2 * math.pi
                    if c[0] == "G2" and a1 >= a0 - 1e-9: a1 -= 2 * math.pi
                    for t in np.linspace(a0, a1, max(3, int(abs(a1 - a0) * r / 0.3) + 2))[1:]:
                        line.append((cx + r * math.cos(t), cy + r * math.sin(t)))
                else: line.append((nx, ny))
            elif (nx, ny) != (x, y) or de < 0: flush()
            x, y = nx, ny
    flush()
    return L, cfg


def draw(rows, path, mm):
    """Model outline (black) under the sliced lines (colour): walls blue, fill grey, bridges and overhangs red."""
    from PIL import Image, ImageDraw
    x0, y0, x1, y1 = mm
    k = min(900 / max(x1 - x0, y1 - y0), 60)
    W, H = int((x1 - x0) * k) + 40, int((y1 - y0) * k) + 60
    im = Image.new("RGB", (W * len(rows), H), "white"); d = ImageDraw.Draw(im)
    for n, (z, area, lines) in enumerate(rows):
        f = lambda p: (n * W + 20 + (p[0] - x0) * k, H - 20 - (p[1] - y0) * k)
        for feat, w, pts in lines:
            col = (220, 60, 50) if re.search("Bridge|Overhang|Floating", feat) else (70, 130, 220) if "Outer" in feat else (150, 190, 240) if "wall" in feat.lower() else (205, 205, 205)
            d.line([f(q) for q in pts], fill=col, width=max(1, int(w * k * 0.92)), joint="curve")
        for p in polys(area):
            for r in [p.exterior, *p.interiors]: d.line([f(q) for q in r.coords], fill="black", width=2)
        d.text((n * W + 20, 8), f"z {z:.2f} mm   black = model outline", fill="black")
    im.save(path)


def slice_mesh(mesh, a, machine, process, filament, work, name="part"):
    """(toolpaths, settings used, shift from mesh to plate, why it failed or None, details). mesh must sit on z=0."""
    # auto-arrange turns round parts, so place the part in the middle of the plate and leave it alone
    bed = np.array([[float(v) for v in q.split("x")] for q in machine["printable_area"]])
    placed = mesh.copy(); placed.apply_translation([*((bed.min(0) + bed.max(0)) / 2 - mesh.bounds.mean(0)[:2]), 0])
    src = f"{work}/{name}.stl"; placed.export(src)
    res, g = run(src, machine, process, filament, work, a.supports)
    if res.get("return_code") != 0 or not os.path.exists(g):
        return {}, {}, (0, 0), str(res.get("error_string", "unknown error")).strip(), {}
    L, cfg = toolpaths(g)
    # some machines print with a fixed nozzle offset (2 mm in Y on the P1 and X1 series), which the G-code has subtracted
    offset = [float(v) for v in re.split("[x,;]", cfg.get("extruder_offset", "0x0"))[:2]]
    shift = placed.bounds[0][:2] - mesh.bounds[0][:2] - offset
    pts = np.concatenate([np.asarray(p) for z in L for f, w, p in L[z] if f not in SKIP] or [np.zeros((1, 2))])
    if (pts.min(0) < mesh.bounds[0][:2] + shift - 1).any() or (pts.max(0) > mesh.bounds[1][:2] + shift + 1).any():
        return L, cfg, shift, "the slicer moved the part on the plate, so layers can't be compared", {}
    return L, cfg, shift, None, dict(plate=res["sliced_plates"][0], head=open(g, errors="replace").read(4000), project=f"{work}/out/sliced.3mf")


def ignored(R, cfg, a, *profiles):
    """The slicer's own "success" only means that it ran. Compares every setting asked for with what the G-code says was used."""
    first = lambda v: (v[0] if isinstance(v, list) and v else v if isinstance(v, str) else "").strip().strip('"').rstrip("%")
    def same(x, y):
        try: return abs(float(x) - float(y)) < 1e-6
        except ValueError: return x == y
    big = {"layer_height", "initial_layer_print_height", "wall_loops", "line_width", "outer_wall_line_width", "elefant_foot_compensation", "sparse_infill_density",
           "top_shell_layers", "bottom_shell_layers", "enable_support", "xy_hole_compensation", "xy_contour_compensation", "brim_type", "nozzle_temperature", "curr_bed_type", *(kv.split("=")[0] for kv in a.set)}
    n = 0
    for p in profiles:
        for k, v in p.items():
            want, got = first(v), first(re.split("[,;]", cfg.get(k, "")))
            if k not in cfg or not want or "gcode" in k or k.endswith("_id") or k == "pre_start_fan_time": continue  # the slicer always sets that last one itself
            n += 1
            if not same(want, got): R.add("FAIL" if k in big else "WARN", "setting ignored", f"asked for {k}={want}, the slicer used {got or 'nothing'}")
    print(f"  {n} settings compared with the ones in the G-code")


def check(stl, a, machine, process, filament):
    R = Report(); mesh = on_bed(load(stl))
    with tempfile.TemporaryDirectory() as work:
        L, cfg, shift, why, info = slice_mesh(mesh, a, machine, process, filament, work, os.path.splitext(os.path.basename(stl))[0])
        if why: R.add("FAIL", "slicer refused", why); return R
        plate, head = info["plate"], info["head"]
        if a.keep: os.makedirs(a.keep, exist_ok=True); shutil.move(info["project"], f"{a.keep}/{os.path.splitext(os.path.basename(stl))[0]}.sliced.3mf")
    grams = re.search(r"total filament weight \[g\] : ([\d.]+)", head)
    print(f"\n{os.path.basename(stl)}: {plate['total_predication'] / 60:.0f} min, {grams.group(1) if grams else '?'} g, {len(L)} layers")
    used = {k: cfg.get(k) for k in ("layer_height", "wall_loops", "sparse_infill_density", "elefant_foot_compensation", "wall_generator", "enable_support", "nozzle_temperature", "curr_bed_type")}
    print("  settings the slicer used:", ", ".join(f"{k}={v}" for k, v in used.items()))
    ignored(R, cfg, a, process, filament)
    if plate.get("warning_message"): R.add("WARN", "slicer warning", plate["warning_message"])

    prev = None; low = 0.0; rows = []
    want = {min(L, key=lambda z: abs(z - q)) for q in a.at} if a.picture else set()
    foot = float(cfg.get("elefant_foot_compensation", 0) or 0)
    for z in sorted(L):
        lines = [(f, w, p) for f, w, p in L[z] if f not in SKIP]
        if not lines: continue
        area = shapely.affinity.translate(section(mesh, min((low + z) / 2 + 0.0037, mesh.bounds[1][2] - 1e-4)), *shift)
        ends = [shapely.affinity.translate(section(mesh, q), *shift) for q in (low + 0.01, min(z - 0.01, mesh.bounds[1][2] - 1e-4))]
        most, least = unary_union([area, *ends]), area.intersection(ends[0]).intersection(ends[1])  # heights round to whole layers; that is not a lost detail
        put = unary_union([LineString(p).buffer(w / 2) for f, w, p in lines])
        rim = least.difference(area.buffer(-0.5))
        for p in polys(rim.difference(put.buffer(0.12 + (foot if prev is None else 0)))):
            if p.area > 0.12:
                R.add("FAIL" if p.area > 0.6 else "WARN", "detail not printed", f"{p.area:.2f} mm2 of the model gets no plastic", np.subtract(p.representative_point().coords[0], shift), z, p.area, cen(p))
        if prev is None and foot:
            # a big corner only gets rounder; a feature that is thinner than a line once trimmed is gone
            cut = area.buffer(-foot, join_style="mitre", mitre_limit=8)
            half = float(cfg.get("initial_layer_line_width", 0.5) or 0.5) / 2
            gone = cut.difference(cut.buffer(-half, join_style="mitre", mitre_limit=1.5).buffer(half + 0.01, join_style="mitre", mitre_limit=1.5)).buffer(-0.005).buffer(foot + 0.02)
            for p in polys(area.difference(put.buffer(max(1.6 * foot, foot + 0.08)))):
                if p.area > 0.004 and p.intersects(gone):
                    R.add("WARN", "first layer loses detail", f"the {foot} mm trim removes a small feature, so layer 2 prints it over air; start it above layer 1, lead in at 45 deg, or --set elefant_foot_compensation=0", np.subtract(p.representative_point().coords[0], shift), z, p.area, cen(p))
        for p in polys(put.difference(most.buffer(0.1))):
            if p.area > 0.12 and not p.buffer(-0.04).is_empty:
                R.add("FAIL" if p.area > 0.6 else "WARN", "hole or gap filled in", f"{p.area:.2f} mm2 of plastic where the model is empty", np.subtract(p.representative_point().coords[0], shift), z, p.area, cen(p))
        if prev is not None and not a.supports:
            for p in polys(put):
                if p.area > 0.1 and p.intersection(prev).area < 0.03:
                    R.add("FAIL", "printed in mid-air", f"{p.area:.2f} mm2 starts with nothing under it", np.subtract(p.representative_point().coords[0], shift), z, p.area, cen(p))
            for f, w, p in lines:
                if "wall" in f.lower():
                    ln = LineString(p); bare = ln.difference(prev)
                    for q in getattr(bare, "geoms", [bare]):
                        if q.length > a.max_bridge:
                            R.add("WARN", "wall over nothing", f"{q.length:.1f} mm of wall has no plastic under its centre line", np.subtract(q.interpolate(0.5, normalized=True).coords[0], shift), z, q.length, q.centroid.coords[0])
        if z in want: rows.append((z, area, lines))
        prev = put; low = z
    lh = float(cfg.get("layer_height", 0.2)); top = mesh.extents[2]
    if top - low > lh * 1.01:
        R.add("FAIL", "top missing", f"the model is {top:.2f} mm tall but printing stops at {low:.2f} mm; what is above is too thin to slice")
    zs = [0.0] + sorted(z for z in L if any(f not in SKIP for f, _, _ in L[z]))
    for u, v in zip(zs, zs[1:]):
        if v - u > lh * 1.9: R.add("FAIL", "layers missing", f"nothing is printed between z {u:.2f} and {v:.2f}")
    if rows:
        m = [c + s for c, s in zip(mesh.bounds[:, :2].flatten(), [*shift, *shift])]
        out = a.picture if len(a.files) == 1 else f"{os.path.splitext(a.picture)[0]}-{os.path.splitext(os.path.basename(stl))[0]}.png"
        draw(rows, out, (m[0], m[1], m[2], m[3])); print("  picture:", out)
    return R


def cen(p):
    return p.centroid.coords[0]


def options(doc):
    P = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    P.add_argument("files", nargs="*")
    P.add_argument("--printer", default="Bambu Lab X2D"); P.add_argument("--nozzle", default="0.4")
    P.add_argument("--process", default="0.20mm Standard"); P.add_argument("--filament", default="Bambu PLA Basic")
    P.add_argument("--plate", default="Textured PEI Plate", help="Bambu plate type: Textured PEI Plate, Cool Plate, Engineering Plate, High Temp Plate")
    P.add_argument("--vendor", default="BBL"); P.add_argument("--list")
    P.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="change a process setting")
    P.add_argument("--supports", action="store_true"); P.add_argument("--json")
    return P


def profiles(a, P):
    """The merged machine, process and filament settings for the parsed options."""
    if hasattr(signal, "SIGPIPE"): signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    if not os.path.exists(APP): sys.exit("No slicer here. Run setup.sh. If the download is refused, say plainly that nothing was sliced.")
    if a.list is not None:
        for kind in ("machine", "process", "filament"):
            print(kind + ":")
            for p in sorted(glob.glob(f"{glob.escape(PROFILES)}/{a.vendor}/{kind}/**/*{glob.escape(a.list)}*.json", recursive=True)):
                if "template" not in p: print("  ", os.path.basename(p)[:-5])
        sys.exit()
    if not a.files: P.error("give at least one STL")
    m = pick(a.vendor, "machine", a.printer if "nozzle" in a.printer else f"{a.printer} {a.nozzle} nozzle")
    p, f = pick(a.vendor, "process", a.process, m), pick(a.vendor, "filament", a.filament, m)
    print(f"machine: {m}\nprocess: {p}\nfilament: {f}")
    machine, process, filament = merged(a.vendor, "machine", m), merged(a.vendor, "process", p), merged(a.vendor, "filament", f)
    for kv in a.set:
        k, v = kv.split("=", 1)
        if k not in process: P.error(f"{k} is not a setting in this process profile")
        process[k] = [v] * len(process[k]) if isinstance(process[k], list) else v
    process["curr_bed_type"] = a.plate
    if a.supports: process["enable_support"] = "1"
    return machine, process, filament


if __name__ == "__main__":
    P = options(__doc__)
    P.add_argument("--max-bridge", type=float, default=3)
    P.add_argument("--picture"); P.add_argument("--at", type=float, nargs="+", default=[0.2, 1.0])
    P.add_argument("--keep", help="folder for the sliced 3MF files")
    a = P.parse_args()
    machine, process, filament = profiles(a, P)
    reports = {s: check(s, a, machine, process, filament) for s in a.files}
    for r in reports.values(): looser(r, P, a, higher=["max_bridge"])
    for s, r in reports.items(): r.show(os.path.basename(s))
    finish(reports, a.json)
