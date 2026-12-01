"""Stage-4 mechanisms test scene: a zip-lock bag sealed shut with a note inside, and a label stuck on a phone.

* The bag (160 x 120 mm canvas pouch, 10 mm cells) lies on the table, mouth toward +x, its top layer's lip turned
  up, a paper note inside at its closed end. Its mouth is sealed (``rss.seal``): the two lips' mouth rows held
  together at three places across it, 2 N peeling one open and pressing it back within 3 mm closing it again.
* The phone (a 70 x 140 x 10 mm rounded slab: a convex mesh, not a box) lies beside it with a 40 x 30 mm paper
  label on its back (``rss.stick``): every label node within 4 mm of the phone's surface is held to the nearest
  point of it, and a bond pulled past 0.05 N lets go.

``physics=rss.SEAL_500HZ``: the phone on MuJoCo at 500 Hz, the bag, the note and the label on SuperDex.
Meshes: ``make_assets.py``.
"""

from pathlib import Path

import robosimstudio as rss
from robosimstudio_materials.cloth import ClothMaterialSpec

ASSETS = Path(__file__).resolve().parent / "assets"

PAPER = ClothMaterialSpec(
    shell="membrane",
    thickness=3.0e-4,
    areal_density=0.12,
    shell_young=1.0e6,
    shell_poisson=0.3,
    particle_radius=1.5e-3,
    friction=0.6,
)
"""A paper label: 0.3 mm, 120 g/m^2, a 1.5 mm contact radius."""

scene = rss.Scene(cell="void", name="mechanisms_stage4", physics=rss.SEAL_500HZ)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.35, 0.3, 0.02), color=(0.55, 0.42, 0.3)))

# the bag, sealed shut, a card inside at its closed end. Built where it rests: its bottom layer 1 mm over the table
# (SuperDex's contact stand-off against a collider), its layers two contact radii (8 mm) apart, the card between
# them a stand-off over the bottom one.
scene.add(rss.bag(name="bag", size=(0.16, 0.12), cells=(16, 12), at=(-0.09, 0.0, 0.005), settle_frames=40))
scene.add(rss.sheet(name="note", size=(0.05, 0.04), cells=(5, 4), at=(-0.155, -0.02, 0.005), material=PAPER, settle_frames=0, color=(0.9, 0.3, 0.3)))
scene.add(rss.seal("zip", "bag", points=3, break_force=2.0, pos_tol=0.003))

# the phone and its label
scene.add(
    rss.body(
        name="phone",
        asset=rss.AssetSpec(path=str(ASSETS / "phone.obj")),
        at=(0.12, 0.0, 0.005),
        mass=0.18,
        color=(0.12, 0.12, 0.14),
    )
)
scene.add(
    rss.sheet(
        name="label",
        size=(0.04, 0.03),
        cells=(8, 6),
        at=(0.12 - 0.02, -0.015, 0.0115),
        material=PAPER,
        settle_frames=10,
        color=(0.95, 0.93, 0.85),
    )
)
scene.add(rss.stick("label_glue", "label", "phone", break_force=0.05, reach=0.004))

scene.add(
    rss.CameraSpec(name="overview", width=640, height=480, fov_y=50.0, eye=(0.0, -0.35, 0.25), look_at=(0.0, 0.0, 0.0))
)

if __name__ == "__main__":
    rss.view(scene.build())
