"""Stage-3 mechanisms test scene: an M8-like bolt seated in a block on a table.

The block (600 g, 60 x 60 x 30 mm) has an 11 mm square hole 20 mm deep; the bolt (20 g, hex head, 8 mm shank
12 mm long) stands in it with its head on the block's top face. Its screw is seated: a loosening torque of
0.05 N m about its axis cracks it, it then travels 1.25 mm out per turn (an M8 coarse thread) and comes free
8 mm out; a loose bolt brought back onto the hole's axis at the thread entry engages again, and turned back in
it seats. Meshes: ``make_assets.py``.
"""

from pathlib import Path

import robosimstudio as rss

ASSETS = Path(__file__).resolve().parent / "assets"


def _mesh(name: str, colliders: list[str]) -> rss.AssetSpec:
    return rss.AssetSpec(path=str(ASSETS / f"{name}.obj"), collision_paths=tuple(str(ASSETS / f"{c}.obj") for c in colliders))


scene = rss.Scene(cell="void", name="mechanisms_stage3", physics=rss.MUJOCO_500HZ)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.35, 0.3, 0.02), color=(0.55, 0.42, 0.3)))
scene.add(
    rss.body(
        name="block",
        asset=_mesh("block", [f"block_collision_{i}" for i in range(5)]),
        at=(0.0, 0.0, 0.015),
        mass=0.6,
        color=(0.45, 0.5, 0.55),
    )
)
scene.add(
    rss.body(
        name="bolt",
        asset=_mesh("bolt", ["bolt_collision_head", "bolt_collision_shank"]),
        at=(0.0, 0.0, 0.030),
        mass=0.02,
        color=(0.8, 0.8, 0.82),
    )
)
scene.add(rss.screw("bolt_screw", "bolt", "block", pitch=0.00125, thread_len=0.008, crack_torque=0.05))

scene.add(
    rss.CameraSpec(name="overview", width=640, height=480, fov_y=50.0, eye=(0.2, -0.2, 0.18), look_at=(0.0, 0.0, 0.02))
)

if __name__ == "__main__":
    rss.view(scene.build())
