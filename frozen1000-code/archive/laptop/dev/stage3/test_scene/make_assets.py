"""Write the test scene's meshes (OBJ, metres): a block with a square hole, a hex-head bolt, and their convex colliders.

    python make_assets.py      # writes assets/*.obj
"""

import math
from pathlib import Path

HERE = Path(__file__).resolve().parent / "assets"

BLOCK_HALF = (0.03, 0.03, 0.015)  # 60 x 60 x 30 mm, origin at its centre
HOLE_HALF = 0.0055  # an 11 mm square hole for an M8 shank (8 mm): 1.5 mm clearance a side
HOLE_BOTTOM = -0.005  # 20 mm deep from the top face
HEAD_R, HEAD_H = 0.0065, 0.0055  # hex head: circumradius, height (above the bolt's origin)
SHANK_R, SHANK_L = 0.004, 0.012  # shank under the origin


def box(lo, hi):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    f = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return v, f


def prism(n, r, z0, z1, phase=0.0):
    ring = [(r * math.cos(phase + 2 * math.pi * k / n), r * math.sin(phase + 2 * math.pi * k / n)) for k in range(n)]
    v = [(x, y, z0) for x, y in ring] + [(x, y, z1) for x, y in ring]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    f += [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    return v, f


def write(name, parts):
    lines, base = [f"# {name}"], 0
    for v, f in parts:
        lines += [f"v {x:.6f} {y:.6f} {z:.6f}" for x, y, z in v]
        for face in f:  # triangulate the fan
            for i in range(1, len(face) - 1):
                lines.append(f"f {face[0] + base + 1} {face[i] + base + 1} {face[i + 1] + base + 1}")
        base += len(v)
    (HERE / f"{name}.obj").write_text("\n".join(lines) + "\n")


def main():
    HERE.mkdir(exist_ok=True)
    hx, hy, hz = BLOCK_HALF
    h = HOLE_HALF
    walls = [
        box((-hx, -hy, -hz), (-h, hy, hz)),
        box((h, -hy, -hz), (hx, hy, hz)),
        box((-h, -hy, -hz), (h, -h, hz)),
        box((-h, h, -hz), (h, hy, hz)),
        box((-h, -h, -hz), (h, h, HOLE_BOTTOM)),
    ]
    write("block", walls)
    for i, w in enumerate(walls):
        write(f"block_collision_{i}", [w])
    head = prism(6, HEAD_R, 0.0, HEAD_H, phase=math.pi / 6)
    shank = prism(16, SHANK_R, -SHANK_L, 0.0)
    write("bolt", [head, shank])
    write("bolt_collision_head", [head])
    write("bolt_collision_shank", [shank])


if __name__ == "__main__":
    main()
