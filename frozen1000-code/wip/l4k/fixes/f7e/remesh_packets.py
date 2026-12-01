"""fixer 7e (898c69ae): substitute 2x-finer tet meshes for the 20 packet TetMeshes of an exported scene.usda.

The twin builds each packet from twin/run/make_assets.py (a regular nx x ny x nz = 10 x 7 x 2 hex grid, 6 tets per hex,
wrinkled top, perimeter pinch from run/refine_assets.py). The fine mesh is the same generator at 2x resolution
(20 x 14 x 4): every coarse node is a fine node, the size, wrinkle and pinch functions are the same, so volume (and with
the same density, mass) is unchanged to the discretisation. Each fine node is carried into the export by the coarse
tet that contains it in the asset's rest frame (barycentric embedding, linear): applied to the exported rest shape it
gives the fine rest shape, applied to the exported start points the fine start points. So the start pose/deformation of
every packet is the exported one, at twice the resolution.

usage: python remesh_packets.py IN_USDA OUT_USDA [--factor 2]   (pxr + numpy)
"""
import argparse
import re

import numpy as np
from pxr import Gf, Sdf, Usd, UsdGeom, Vt

ap = argparse.ArgumentParser()
ap.add_argument("inp")
ap.add_argument("out")
ap.add_argument("--factor", type=int, default=2)
args = ap.parse_args()


def packet(k, f=1):
    nx, ny, nz = 10 * f, 7 * f, 2 * f
    L, W, H = .176, .116, .028
    v = []
    for i in range(nx + 1):
        for j in range(ny + 1):
            for z in range(nz + 1):
                x = (i / nx - .5) * L
                y = (j / ny - .5) * W
                edge = max(abs(2 * i / nx - 1), abs(2 * j / ny - 1))
                wrinkle = .0018 * np.sin((i / f) * 2.1 + (j / f) * 1.6 + k) * edge ** 2
                zz = z / nz * H + (wrinkle if z == nz else 0)
                xx = x + .0015 * np.sin((j / f) * 2 + k) * abs(2 * i / nx - 1) ** 4
                yy = y + .0012 * np.sin((i / f) * 1.7 + k) * abs(2 * j / ny - 1) ** 4
                v.append((xx, yy, zz))

    def ix(i, j, z):
        return (i * (ny + 1) + j) * (nz + 1) + z
    t = []
    for i in range(nx):
        for j in range(ny):
            for z in range(nz):
                a, b, c, d, e, f_, g, h = [ix(i + di, j + dj, z + dz) for di, dj, dz in
                                           [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0), (0, 0, 1), (1, 0, 1), (0, 1, 1), (1, 1, 1)]]
                t.extend([(a, b, d, h), (a, d, c, h), (a, c, g, h), (a, g, e, h), (a, e, f_, h), (a, f_, b, h)])
    v = np.array(v)
    edge = np.maximum(abs(v[:, 0] / .088), abs(v[:, 1] / .058))  # refine_assets.py pinch
    v[:, 2] *= (1 - .35 * np.clip(edge, 0, 1) ** 8)
    return v, np.array(t)


def embed(X, V, T):
    """for each point of X: (tet index, barycentric 4) in mesh (V, T); nearest tet for points on faces."""
    A = V[T[:, 0]]
    M = np.stack([V[T[:, 1]] - A, V[T[:, 2]] - A, V[T[:, 3]] - A], -1)
    Mi = np.linalg.inv(M)
    out_t, out_w = np.zeros(len(X), int), np.zeros((len(X), 4))
    for n, x in enumerate(X):
        b = np.einsum("tij,tj->ti", Mi, x - A)
        w = np.concatenate([1 - b.sum(1, keepdims=True), b], 1)
        best = int(np.argmax(w.min(1)))
        out_t[n], out_w[n] = best, w[best]
    return out_t, out_w


def surface_faces(T, V):
    faces = np.concatenate([T[:, [0, 1, 2]], T[:, [0, 1, 3]], T[:, [0, 2, 3]], T[:, [1, 2, 3]]])
    opp = np.concatenate([T[:, 3], T[:, 2], T[:, 1], T[:, 0]])
    key = np.sort(faces, axis=1)
    _, inv, cnt = np.unique(key, axis=0, return_inverse=True, return_counts=True)
    keep = cnt[inv.reshape(-1)] == 1
    F, O = faces[keep], opp[keep]
    # orient outward: normal away from the opposite vertex
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    flip = (n * (V[O] - V[F[:, 0]])).sum(1) > 0
    F[flip] = F[flip][:, [0, 2, 1]]
    return F


stage = Usd.Stage.Open(args.inp)
report = {}
for p in list(stage.Traverse()):
    if p.GetTypeName() != "TetMesh" or not re.fullmatch(r"packaged_(pile|\d\d)", p.GetName()):
        continue
    k = 0 if p.GetName() == "packaged_pile" else int(p.GetName().split("_")[1])
    Vc, Tc = packet(k, 1)
    _, Tf = packet(k, args.factor)
    Tex = np.asarray(p.GetAttribute("tetVertexIndices").Get(), int)
    pts = np.asarray(p.GetAttribute("points").Get(), float)
    rest = np.asarray(p.GetAttribute("omniphysics:restShapePoints").Get(), float)
    assert len(pts) == len(Vc) and len(Tex) == len(Tc), (p.GetName(), len(pts), len(Vc))
    assert np.array_equal(np.sort(Tex, 1), np.sort(Tc, 1)), f"{p.GetName()}: tet order differs from make_assets"
    f = args.factor
    nx, ny, nz = 10, 7, 2

    def refine(P):
        """trilinear refinement of the coarse hex grid (node (i,j,z) of make_assets) by f per axis."""
        G = P.reshape(nx + 1, ny + 1, nz + 1, 3)
        out = np.zeros((nx * f + 1, ny * f + 1, nz * f + 1, 3))
        for I in range(nx * f + 1):
            i0 = min(I // f, nx - 1); u = I / f - i0
            for J in range(ny * f + 1):
                j0 = min(J // f, ny - 1); v = J / f - j0
                for K in range(nz * f + 1):
                    k0 = min(K // f, nz - 1); w = K / f - k0
                    c = G[i0:i0 + 2, j0:j0 + 2, k0:k0 + 2]
                    out[I, J, K] = (c[0, 0, 0] * (1 - u) * (1 - v) * (1 - w) + c[1, 0, 0] * u * (1 - v) * (1 - w)
                                    + c[0, 1, 0] * (1 - u) * v * (1 - w) + c[1, 1, 0] * u * v * (1 - w)
                                    + c[0, 0, 1] * (1 - u) * (1 - v) * w + c[1, 0, 1] * u * (1 - v) * w
                                    + c[0, 1, 1] * (1 - u) * v * w + c[1, 1, 1] * u * v * w)
        return out.reshape(-1, 3)
    fp, fr = refine(pts), refine(rest)
    p.GetAttribute("points").Set(Vt.Vec3fArray.FromNumpy(fp.astype(np.float32)))
    p.GetAttribute("omniphysics:restShapePoints").Set(Vt.Vec3fArray.FromNumpy(fr.astype(np.float32)))
    tets = [Gf.Vec4i(*map(int, t)) for t in Tf]
    p.GetAttribute("tetVertexIndices").Set(tets)
    p.GetAttribute("omniphysics:restTetVtxIndices").Set(tets)
    p.GetAttribute("surfaceFaceVertexIndices").Set(UsdGeom.TetMesh.ComputeSurfaceFaces(UsdGeom.TetMesh(p)))
    p.GetAttribute("extent").Set(Vt.Vec3fArray([Gf.Vec3f(*map(float, fp.min(0))), Gf.Vec3f(*map(float, fp.max(0)))]))
    # a bind pose, if 7d's exporter wrote one, must follow the rest
    bp = p.GetAttribute("deformablePose:default:omniphysics:points")
    if bp and bp.IsValid() and bp.Get() is not None:
        bp.Set(Vt.Vec3fArray.FromNumpy(fr.astype(np.float32)))
    vol = lambda P, T: float(np.abs(np.einsum("ij,ij->i", np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]), P[T[:, 3]] - P[T[:, 0]])).sum() / 6)  # noqa: E731
    report[p.GetName()] = {"verts": [len(Vc), len(fp)], "tets": [len(Tc), len(Tf)],
                           "rest_vol_ratio": round(vol(fr, Tf) / vol(rest, Tc), 5),
                           "start_vol_ratio": round(vol(fp, Tf) / vol(pts, Tc), 5)}
stage.GetRootLayer().Export(args.out)
import json  # noqa: E402
print(json.dumps(report))
