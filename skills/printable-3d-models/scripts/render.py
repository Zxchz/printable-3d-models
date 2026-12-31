#!/usr/bin/env python3
"""One picture with everything worth looking at: four outside views, the underside, and cuts through the part.

  python3 render.py part.stl [more.stl ...] -o look.png [--cut x=0 --cut z=3.2] [--no-red] [--only iso]

Several files are drawn together in their own coordinates, each in its own colour, so an assembly shows as one.
Red marks undersides steeper than 50 degrees from vertical that are off the bed. A cut face is orange.
Use --only with one of iso, back, front, right, top, under, or cut for one large view.
"""
import argparse, warnings
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray, vtk_to_numpy
from PIL import Image, ImageDraw
from common import *

warnings.filterwarnings("ignore", category=DeprecationWarning)
vtk.vtkObject.GlobalWarningDisplayOff(); vtk.vtkLogger.SetStderrVerbosity(vtk.vtkLogger.VERBOSITY_OFF)

P = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
P.add_argument("files", nargs="+"); P.add_argument("-o", required=True); P.add_argument("--cut", action="append", default=[])
P.add_argument("--no-red", action="store_true"); P.add_argument("--only"); P.add_argument("--size", type=int, default=560)
a = P.parse_args()
COL = [(.62, .70, .80), (.86, .74, .50), (.60, .78, .62), (.80, .62, .74), (.72, .72, .72)]
M = [load(f) for f in a.files]
lo, hi = np.min([m.bounds[0] for m in M], 0), np.max([m.bounds[1] for m in M], 0); mid = (lo + hi) / 2; big = float(np.linalg.norm(hi - lo))


def data(m, color, red):
    V = m.triangles.reshape(-1, 3); n = len(m.faces)
    pd = vtk.vtkPolyData(); pt = vtk.vtkPoints(); pt.SetData(numpy_to_vtk(V.copy(), deep=1)); pd.SetPoints(pt)
    ca = vtk.vtkCellArray(); ca.SetCells(n, numpy_to_vtkIdTypeArray(np.c_[np.full(n, 3), np.arange(3 * n).reshape(-1, 3)].astype(np.int64).ravel(), deep=1)); pd.SetPolys(ca)
    c = np.tile(np.array(color) * 255, (n, 1))
    if red:
        c[(m.face_normals[:, 2] < -np.sin(np.radians(50))) & (m.triangles[:, :, 2].min(1) > m.bounds[0][2] + 0.05)] = (225, 60, 50)
    arr = numpy_to_vtk(c.astype(np.uint8), deep=1); pd.GetCellData().SetScalars(arr)
    return pd


def shot(view, up, meshes, red, label):
    ren = vtk.vtkRenderer(); ren.SetBackground(1, 1, 1)
    for m, c, r in meshes:
        mp = vtk.vtkPolyDataMapper(); mp.SetInputData(data(m, c, r and red)); ac = vtk.vtkActor(); ac.SetMapper(mp)
        ac.GetProperty().SetAmbient(.35); ac.GetProperty().SetDiffuse(.7); ren.AddActor(ac)
        fe = vtk.vtkFeatureEdges(); cl = vtk.vtkCleanPolyData(); cl.SetInputData(mp.GetInput()); fe.SetInputConnection(cl.GetOutputPort())
        fe.SetFeatureAngle(25); fe.ManifoldEdgesOff(); fe.ColoringOff(); em = vtk.vtkPolyDataMapper(); em.SetInputConnection(fe.GetOutputPort()); em.ScalarVisibilityOff()
        ea = vtk.vtkActor(); ea.SetMapper(em); ea.GetProperty().SetColor(.12, .12, .15); ea.GetProperty().SetLineWidth(1.4); ren.AddActor(ea)
    w = vtk.vtkRenderWindow(); w.SetOffScreenRendering(1); w.SetSize(a.size, a.size); w.SetMultiSamples(4); w.AddRenderer(ren)
    cam = ren.GetActiveCamera(); cam.ParallelProjectionOn(); cam.SetFocalPoint(*mid); cam.SetPosition(*(mid + np.array(view, float) / np.linalg.norm(view) * big * 3)); cam.SetViewUp(*up)
    ren.ResetCamera(); d = np.array(view, float) / np.linalg.norm(view); rt = np.cross(up, d); rt /= np.linalg.norm(rt); u2 = np.cross(d, rt)
    box = (np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) - mid)
    cam.SetParallelScale(1.08 * max(np.abs(box @ rt).max(), np.abs(box @ u2).max())); w.Render()
    g = vtk.vtkWindowToImageFilter(); g.SetInput(w); g.ReadFrontBufferOff(); g.Update(); im = g.GetOutput(); d = im.GetDimensions()
    img = Image.fromarray(vtk_to_numpy(im.GetPointData().GetScalars()).reshape(d[1], d[0], -1)[::-1, :, :3].copy())
    ImageDraw.Draw(img).text((8, 6), label, fill="black"); return img


full = [(m, COL[i % len(COL)], True) for i, m in enumerate(M)]
views = {"iso": ((-1, -1.3, .9), (0, 0, 1)), "back": ((1, 1.3, .9), (0, 0, 1)), "front": ((0, -1, 0), (0, 0, 1)), "right": ((1, 0, 0), (0, 0, 1)), "top": ((0, 0, 1), (0, 1, 0)), "under": ((-1, -1.3, -1), (0, 0, 1))}
shots = [shot(v, u, full, not a.no_red, k) for k, (v, u) in views.items() if a.only in (None, k)]
cuts = a.cut or [f"x={mid[0]:.3f}", f"y={mid[1]:.3f}"]
for c in cuts if a.only in (None, "cut") else []:
    ax, v = c.split("="); i = "xyz".index(ax.strip().lower()); v = float(v); n = np.zeros(3); n[i] = -1 if i != 1 else 1; o = np.zeros(3); o[i] = v
    parts = []
    for m, col, _ in full:
        if m.bounds[0][i] < v < m.bounds[1][i]:
            import manifold3d as m3
            s = m3.Manifold(m3.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32))).trim_by_plane(n.tolist(), float(n @ o)).to_mesh()
            if len(s.tri_verts):
                t = trimesh.Trimesh(np.asarray(s.vert_properties)[:, :3], np.asarray(s.tri_verts), process=False)
                face = (np.abs(t.triangles[:, :, i] - v) < 1e-3).all(1)
                for keep, q in ((~face, col), (face, tuple(np.clip(np.array(col) * .35 + np.array((.95, .5, .1)) * .65, 0, 1)))):
                    if keep.any(): parts.append((trimesh.Trimesh(t.vertices, t.faces[keep], process=False), q, False))
        elif (m.bounds[0][i] >= v) == (n[i] > 0): parts.append((m, col, False))
    look = -n * 1.0; look = look + np.array([(.0, -.0, .0), (0, 0, 0), (0, 0, 0)][i])
    if parts: shots.append(shot(look, (0, 1, 0) if i == 2 else (0, 0, 1), parts, False, f"cut {c}"))
    else: print(f"cut {c} misses the part")
if not shots: raise SystemExit("nothing to draw")
n = min(4, len(shots)); rows = -(-len(shots) // n); S = a.size
out = Image.new("RGB", (S * n, S * rows), "white")
for k, im in enumerate(shots): out.paste(im, (k % n * S, k // n * S))
out.save(a.o); print(f"{a.o}: {len(shots)} views, size {np.round(hi - lo, 2).tolist()} mm")
