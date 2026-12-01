"""Generates the twin's meshes into assets/ (run with the repo's .venv python; scene.py only reads them).

dustpan_1: compound of box/prism colliders + one visual OBJ with MTL colours (white body, grey lip).
broom_1:   compound (bristle fan, head, handle) + visual OBJ (white plastic, grey bristles, grey grip).
tissue_1:  tetrahedral mesh (.npz) of a crumpled, twisted wad: two lumps and a neck, noisy surface.
table_1_top: rounded (oval-cornered) marble top, visual only, UV-mapped for the marble crop.
"""

from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
A = HERE / "assets"
A.mkdir(exist_ok=True)


def prism(poly_xy, z0, z1):
    """Vertices + quad/tri faces of a convex prism over a CCW polygon."""
    n = len(poly_xy)
    v = [(x, y, z0) for x, y in poly_xy] + [(x, y, z1) for x, y in poly_xy]
    f = [list(range(n))[::-1], list(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        f.append([i, j, n + j, n + i])
    return v, f


def box(x0, x1, y0, y1, z0, z1):
    return prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z0, z1)


def sloped_box(x0, x1, y0, y1, zb0, zt0, zb1, zt1):
    """A box whose bottom/top z vary linearly along x (zb0/zt0 at x0, zb1/zt1 at x1)."""
    v = [(x0, y0, zb0), (x1, y0, zb1), (x1, y1, zb1), (x0, y1, zb0),
         (x0, y0, zt0), (x1, y0, zt1), (x1, y1, zt1), (x0, y1, zt0)]
    f = [[3, 2, 1, 0], [4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)]
    return v, f


def write_obj(path, parts, mtl=None):
    """parts: list of (verts, faces, material_name)."""
    lines = []
    if mtl:
        lines.append(f"mtllib {mtl}")
    off = 1
    for v, f, m in parts:
        if m:
            lines.append(f"usemtl {m}")
        lines += [f"v {x:.6f} {y:.6f} {z:.6f}" for x, y, z in v]
        lines += ["f " + " ".join(str(i + off) for i in face) for face in f]
        off += len(v)
    path.write_text("\n".join(lines) + "\n")


def write_mtl(path, mats):
    out = []
    for name, (r, g, b) in mats.items():
        out += [f"newmtl {name}", f"Kd {r:.3f} {g:.3f} {b:.3f}", "Ka 0 0 0", "Ks 0.1 0.1 0.1", "d 1", ""]
    path.write_text("\n".join(out))


# ---------------------------------------------------------------- dustpan (body frame: pan centre on the table;
# +x toward the handle (back), -x the open front with its grey rubber lip)
L, W, Wb, H = 0.063, 0.072, 0.058, 0.036  # pan half-depth, half-width front/back, back-wall height


def wall(p0, p1, t, h0, h1, z0=0.003):
    """A wall along p0->p1 (thickness t to its left), heights h0 at p0 and h1 at p1."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    n = (dx * dx + dy * dy) ** 0.5
    nx, ny = -dy / n * t, dx / n * t
    v = [(x0, y0, z0), (x1, y1, z0), (x1 + nx, y1 + ny, z0), (x0 + nx, y0 + ny, z0),
         (x0, y0, h0), (x1, y1, h1), (x1 + nx, y1 + ny, h1), (x0 + nx, y0 + ny, h0)]
    f = [[3, 2, 1, 0], [4, 5, 6, 7]] + [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)]
    return v, f


t = 0.004
# outline of the pan's inner wall face, front-right -> around the rounded back -> front-left (CCW seen from above)
Rc = 0.022
outline = [(-L + 0.004, -W + 0.0005)]
for a_ in np.radians(np.linspace(-90, 0, 4)):
    outline.append((L - 0.005 - Rc + Rc * np.cos(a_), -Wb + Rc + Rc * np.sin(a_)))
for a_ in np.radians(np.linspace(0, 90, 4)):
    outline.append((L - 0.005 - Rc + Rc * np.cos(a_), Wb - Rc + Rc * np.sin(a_)))
outline.append((-L + 0.004, W - 0.0005))


def wall_h(p):
    """Side walls rise from 8 mm at the front to H at the back."""
    return 0.008 + (H - 0.008) * np.clip((p[0] + L) / (2 * L - 0.02), 0, 1)


dust = {"floor": prism([(-L, -W)] + outline[1:-1] + [(-L, W)], 0.0, 0.003)}
for i in range(len(outline) - 1):
    p0, p1 = outline[i], outline[i + 1]
    # wall thickness goes outward: walk CCW, so the outside is to the right; swap ends to put it on the left
    dust[f"wall{i}"] = wall(p1, p0, t, wall_h(p1), wall_h(p0))
dust["handle"] = sloped_box(L - 0.002, L + 0.085, -0.010, 0.010, H - 0.012, H - 0.002, H - 0.004, H + 0.005)
dust["lip"] = box(-L - 0.012, -L, -W + 0.003, W - 0.003, 0.0, 0.0015)
write_mtl(A / "dustpan.mtl", {"white": (0.93, 0.93, 0.92), "grey": (0.55, 0.56, 0.57)})
write_obj(A / "dustpan.obj",
          [(v, f, "grey" if k == "lip" else "white") for k, (v, f) in dust.items()], mtl="dustpan.mtl")
dust_col = dict(dust)
dust_col["floor"] = prism([(-L, -W), (L - 0.006, -Wb), (L - 0.006, Wb), (-L, W)], 0.0, 0.003)  # 4-corner contact face
for k, (v, f) in dust_col.items():
    write_obj(A / f"dustpan_col_{k}.obj", [(v, f, None)])
(A / "dustpan_parts.txt").write_text("\n".join(dust))

# ---------------------------------------------------------------- broom (body frame: head/bristle joint on the
# table; +x toward the handle end, bristle tips at -x; lying flat as in the first frame)
fan = [(-0.120, -0.056), (0.0, -0.043), (0.0, 0.043), (-0.120, 0.056)]
ang = np.linspace(-np.pi / 2, np.pi / 2, 13)
head_poly = [(0.0 + 0.032 * np.cos(a) * 1.0, 0.044 * np.sin(a)) for a in ang]  # half-ellipse toward +x
head_poly = [(-0.004, 0.044)] + [(x, -y) for x, y in head_poly][::-1][::-1]
head_poly = [(-0.004, -0.044)] + [(0.032 * np.cos(a), 0.044 * np.sin(a)) for a in ang] + [(-0.004, 0.044)]
head_poly = [(-0.004, -0.044)] + [(0.032 * np.cos(a), 0.044 * np.sin(a)) for a in ang[1:-1]] + [(-0.004, 0.044)]
broom = {
    "bristles": (prism(fan, 0.0, 0.010), "grey"),
    "head": (prism(head_poly, 0.0, 0.020), "white"),
    "handle": (box(0.030, 0.140, -0.009, 0.009, 0.0, 0.015), "white"),
}
grip = box(0.040, 0.058, -0.006, 0.006, 0.015, 0.0165)
hole = box(0.118, 0.132, -0.004, 0.004, 0.015, 0.0157)
write_mtl(A / "broom.mtl", {"white": (0.94, 0.94, 0.93), "grey": (0.84, 0.87, 0.90),
                            "darkgrey": (0.45, 0.46, 0.47), "hole": (0.08, 0.08, 0.08)})
write_obj(A / "broom.obj", [(v, f, m) for k, ((v, f), m) in broom.items()]
          + [(grip[0], grip[1], "darkgrey"), (hole[0], hole[1], "hole")], mtl="broom.mtl")
for k, ((v, f), m) in broom.items():
    write_obj(A / f"broom_col_{k}.obj", [(v, f, None)])

# ---------------------------------------------------------------- tissue (tet mesh, origin at its centre on the table)
rng = np.random.default_rng(7)
h = 0.0065
xs = np.arange(-0.065, 0.066, h)
ys = np.arange(-0.055, 0.056, h)
zs = np.arange(0.0, 0.036, h)


def ell(p, c, r):
    return np.sqrt((((p - c) / r) ** 2).sum(-1))


def seg_d(p, a, b, r):
    ab = b - a
    s = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + s[..., None] * ab), axis=-1) / r


cA = np.array([0.034, -0.023, 0.011])
cB = np.array([-0.029, 0.016, 0.010])


def inside(p):
    d = np.minimum(ell(p, cA, np.array([0.022, 0.015, 0.011])),
                   ell(p, cB, np.array([0.032, 0.027, 0.011])))
    d = np.minimum(d, seg_d(p, cA, cB, 0.011))
    # crumple: lumpy surface
    bump = (0.10 * np.sin(p[..., 0] * 260 + 1.3) * np.sin(p[..., 1] * 230 + 0.4) * np.cos(p[..., 2] * 300)
            + 0.07 * np.sin(p[..., 0] * 610 + p[..., 1] * 410) * np.cos(p[..., 1] * 520 - 0.7))
    return d + bump < 1.0


X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
nodes = np.stack([X, Y, Z], -1)
nx, ny, nz = X.shape
cen = (nodes[:-1, :-1, :-1] + h / 2)
keep = inside(cen)
idx = lambda i, j, k: (i * ny + j) * nz + k
# Kuhn 6-tet split along the (0,0,0)-(1,1,1) diagonal: conforming across neighbours.
paths = [(1, 2, 4), (1, 4, 2), (2, 1, 4), (2, 4, 1), (4, 1, 2), (4, 2, 1)]
tets = []
for i, j, k in zip(*np.nonzero(keep)):
    corner = lambda b: idx(i + (b & 1), j + ((b >> 1) & 1), k + ((b >> 2) & 1))
    for pth in paths:
        b, seq = 0, [corner(0)]
        for s in pth:
            b |= s
            seq.append(corner(b))
        tets.append(seq)
tets = np.array(tets)
used, inv = np.unique(tets, return_inverse=True)
verts = nodes.reshape(-1, 3)[used].copy()
tets = inv.reshape(-1, 4)
# jitter for a crumpled look, keep the bottom layer on the table plane
jit = rng.uniform(-0.0016, 0.0016, verts.shape)
jit[verts[:, 2] < 1e-6, 2] = 0.0
verts += jit
verts[:, 2] = np.maximum(verts[:, 2], 0.0)
# orient tets positively
a, b, c, d = (verts[tets[:, n]] for n in range(4))
vol = np.einsum("ij,ij->i", np.cross(b - a, c - a), d - a)
tets[vol < 0] = tets[vol < 0][:, [0, 2, 1, 3]]
print("min tet vol", np.abs(vol).min()); np.savez(A / "tissue.npz", vertices=verts, tets=tets)
e = np.concatenate([verts[tets[:, i]] - verts[tets[:, j]] for i in range(4) for j in range(i + 1, 4)])
print("tissue", verts.shape, tets.shape, "extent", verts.min(0), verts.max(0),
      "edge min/mean", np.linalg.norm(e, axis=1).min(), np.linalg.norm(e, axis=1).mean())

# ---------------------------------------------------------------- table top (visual, textured, rounded corners)
X0, X1, Y0, Y1, R = -0.27, 0.42, -0.30, 0.235, 0.16
pts = []
for (cx, cy, a0) in [(X1 - R, Y1 - R, 0), (X0 + R, Y1 - R, 90), (X0 + R, Y0 + R, 180), (X1 - R, Y0 + R, 270)]:
    for a in np.radians(np.linspace(a0, a0 + 90, 7)):
        pts.append((cx + R * np.cos(a), cy + R * np.sin(a)))
v, f = prism(pts, -0.020, 0.0)
tile = 0.30  # metres per texture repeat
lines = ["mtllib table.mtl", "usemtl marble"] + [f"v {x:.5f} {y:.5f} {z:.5f}" for x, y, z in v]
lines += [f"vt {(x - X0) / tile:.4f} {(y - Y0) / tile:.4f}" for x, y, z in v]
lines += ["f " + " ".join(f"{i + 1}/{i + 1}" for i in face) for face in f]
(A / "table_top.obj").write_text("\n".join(lines) + "\n")
(A / "table.mtl").write_text("newmtl marble\nKd 1 1 1\nmap_Kd marble.png\n")
im = Image.open(HERE / "ref" / "t000.00.jpg").convert("RGB")
crop = im.crop((150, 420, 470, 740)).resize((512, 512))
from PIL import ImageEnhance
crop = ImageEnhance.Color(ImageEnhance.Contrast(crop).enhance(1.35)).enhance(0.6)  # less tan, deeper blacks  # bare marble, left of the dustpan, no highlight/object
big = Image.new("RGB", (1024, 1024))  # mirrored 2x2: seamless tiling
big.paste(crop, (0, 0)); big.paste(crop.transpose(Image.FLIP_LEFT_RIGHT), (512, 0))
big.paste(crop.transpose(Image.FLIP_TOP_BOTTOM), (0, 512)); big.paste(crop.transpose(Image.ROTATE_180), (512, 512))
big.save(A / "marble.png")
print("ok")
