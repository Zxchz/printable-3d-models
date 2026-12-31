#!/usr/bin/env python3
"""Puts a pause into a Bambu Studio project, then slices that same file and proves where the printer stops.

  python3 slice_check.py part.stl ... --keep out          (makes out/part.sliced.3mf with all the settings)
  python3 add_pause.py out/part.sliced.3mf --open-until 4.0 -o part-with-pause.3mf

--open-until is the height of the top of the pocket: the last height, in mm from the plate, at which it is still open.
The printer finishes that layer, stops, and closes the pocket after Resume. Repeat the option for several pauses.
It works on any Bambu project 3MF, multicolour ones included. The result holds the project, not old toolpaths, so it is
sliced again when it is opened. Send this file, and no other copy of the design that lacks the pause.
"""
import argparse, json, os, re, subprocess, sys, tempfile, zipfile
from slice_check import APP, toolpaths, SKIP


def slice_project(path, work):
    r = subprocess.run([APP, "--slice", "0", "--debug", "2", "--outputdir", work, os.path.abspath(path)], capture_output=True, text=True, timeout=1800)
    try: res = json.load(open(f"{work}/result.json"))
    except OSError: res = {"return_code": r.returncode, "error_string": (r.stdout + r.stderr)[-500:]}
    if res.get("return_code") != 0: sys.exit("the slicer refused the project: " + str(res.get("error_string")))
    return f"{work}/plate_1.gcode"


def write(src, dst, tops, code):
    rows = "".join(f'<layer top_z="{z:g}" type="1" extruder="1" color="" extra="" gcode="{code}"/>\n' for z in tops)
    xml = f'<?xml version="1.0" encoding="utf-8"?>\n<custom_gcodes_per_layer>\n<plate>\n<plate_info id="1"/>\n{rows}<mode value="MultiAsSingle"/>\n</plate>\n</custom_gcodes_per_layer>\n'
    with zipfile.ZipFile(src) as a, zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as b:
        for n in a.namelist():
            if re.search(r"plate_\d+\.gcode(\.md5)?$|custom_gcode_per_layer|slice_info", n): continue
            d = a.read(n)
            if n.endswith("model_settings.config"): d = re.sub(rb'\s*<metadata key="gcode_file"[^>]*/>', b"", d)
            b.writestr(n, d)
        b.writestr("Metadata/custom_gcode_per_layer.xml", xml)


def stops(gcode, code):
    """[(top of the last layer finished before the stop, top of the next one)]"""
    z = None; out = []; waiting = False; body = False
    for line in open(gcode, errors="replace"):
        if line.startswith("; Z_HEIGHT:"):
            new = float(line[11:])
            if waiting: out.append((z if not at_new else prev, new if not at_new else z)); waiting = False
            prev, z, body = z, new, False
        elif line.startswith("; FEATURE:"): body = True
        elif line.strip().split(";")[0].strip() == code and z is not None and not waiting:
            waiting = True; at_new = not body
            if at_new: out.append((prev, z)); waiting = False
    return out


if __name__ == "__main__":
    P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    P.add_argument("project"); P.add_argument("--open-until", type=float, action="append", required=True); P.add_argument("-o", required=True)
    a = P.parse_args()
    if not os.path.exists(APP): sys.exit("No slicer here, so a pause can't be proved. Tell the person to add it in the preview slider.")
    cfg = json.loads(zipfile.ZipFile(a.project).read("Metadata/project_settings.config"))
    code = (cfg.get("machine_pause_gcode") or "M400 U1").strip()
    with tempfile.TemporaryDirectory() as w:
        L, _ = toolpaths(slice_project(a.project, w))
        zs = sorted(z for z in L if any(f not in SKIP for f, _, _ in L[z]))
        tops = []
        for h in a.open_until:
            last = [z for z in zs if z <= h + 0.02]; nxt = [z for z in zs if z > h + 0.02]
            if not last or not nxt: sys.exit(f"{h} mm is outside the print ({zs[0]} to {zs[-1]} mm)")
            if h - last[-1] > 0.02: print(f"WARN: no layer ends at {h} mm. The pocket really closes above {last[-1]} mm, so it is {h - last[-1]:.2f} mm shallower than drawn")
            tops.append(nxt[0])
        write(a.project, a.o, sorted(tops), code)
    with tempfile.TemporaryDirectory() as w:
        got = stops(slice_project(a.o, w), code)
    bad = False
    for t in sorted(tops):
        hit = [g for g in got if abs(g[1] - t) < 0.011]
        if hit: print(f"PASS: stops after the layer that ends at {hit[0][0]} mm, before the one that ends at {hit[0][1]} mm")
        else: bad = True; print(f"FAIL: no stop before the layer that ends at {t} mm; found {got}")
    print(a.o); sys.exit(bad)
