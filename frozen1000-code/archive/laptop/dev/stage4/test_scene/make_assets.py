"""The stage-4 test scene's mesh: a phone in its case, a rounded slab 70 x 140 x 10 mm (a convex mesh, not a box)."""

from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent / "assets"


def rounded_slab(length=0.14, width=0.07, height=0.010, corner=0.010, edge=0.003, sections=8):
    """Convex hull of a rectangle with rounded corners, its top and bottom edges chamfered."""
    pts = []
    for z, inset in ((-height / 2, edge), (-height / 2 + edge, 0.0), (height / 2 - edge, 0.0), (height / 2, edge)):
        for cx, cy, a0 in ((1, 1, 0.0), (-1, 1, 0.5 * np.pi), (-1, -1, np.pi), (1, -1, 1.5 * np.pi)):
            for t in np.linspace(a0, a0 + 0.5 * np.pi, sections):
                r = corner - inset
                pts.append((cx * (length / 2 - corner) + r * np.cos(t), cy * (width / 2 - corner) + r * np.sin(t), z))
    return trimesh.convex.convex_hull(np.asarray(pts))


if __name__ == "__main__":
    HERE.mkdir(exist_ok=True)
    mesh = rounded_slab()
    mesh.export(HERE / "phone.obj")
    print("phone.obj", len(mesh.vertices), "vertices", len(mesh.faces), "faces, extents", mesh.extents)
