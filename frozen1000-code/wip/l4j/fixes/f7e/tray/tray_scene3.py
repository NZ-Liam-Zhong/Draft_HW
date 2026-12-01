"""fixer 7e GX011574 probe v3: the twin's column (0,0) exactly: three static slab-walled boxes, the free hollow_tray on
top at .273 (resting on the walls of the box below), and its pin heap. VARIANT free|static; SETTLE frames (default 180)."""
import os
from pathlib import Path
import robosimstudio as rss
import tray_geometry  # noqa: F401  the twin's hollow_tray entity
from robosimstudio_materials.mpm import ParticleMaterialSpec
A = Path(os.environ["TW"]) / "assets"
PIN = ParticleMaterialSpec(density=4600., young_modulus=1e15, friction=.55, yield_pressure=1e15, color=(.46, .51, .50))
physics = rss.GRANULAR_60HZ.with_backend('granular', rss.backend('mpm', voxel_size=.006, max_active_cell_count=262144, max_leaf_node_count=4096,
    max_lower_node_count=128, max_upper_node_count=32, project_outside=True, project_gap=.03))
if os.environ.get("MASS"):
    physics = physics.with_(coupling=physics.coupling.with_(mass_scale=float(os.environ["MASS"])))
scene = rss.Scene(cell='void', name='tray_probe3', physics=physics)
scene.add(rss.slab(name='floor', half=(1, 1, .04), at=(0, 0, -.04), color=(1, 1, 1)))
x, y = .43, -.15
static = os.environ.get("VARIANT", "free") == "static"


def wood_box(name, z, free=False):
    if free:
        return scene.add(rss.body(name=name, entity="hollow_tray", asset=rss.AssetSpec(path=str(A / 'wooden_tray.obj')),
                                  at=(x, y, z), collider='shell', cavity=(-.141, -.126, .014, .141, .126, .09), mass=.58,
                                  friction=.65, color=(1., 1., 1.), static=static))
    scene.add(rss.slab(name=name, half=(.16, .145, .007), at=(x, y, z + .007), color=(1, 1, 1)))
    for side, dx, dy, hx, hy in [('L', -.1505, 0, .0095, .145), ('R', .1505, 0, .0095, .145), ('F', 0, -.1355, .141, .0095), ('B', 0, .1355, .141, .0095)]:
        scene.add(rss.slab(name=name + '_' + side, half=(hx, hy, .038), at=(x + dx, y + dy, z + .052), color=(1, 1, 1)))


for lev in range(3):
    wood_box('box_stack' if lev == 2 else f'stack_0_0_{lev}', .091 * lev)
wood_box('wooden_box', .273, free=True)
scene.add(rss.heap(name='metal_pins', size=(.260, .230, .047), at=(x, y, .291), material=PIN, particle_spacing=.004,
                   containers=('wooden_box',), container_margin=.002, settle_frames=int(os.environ.get("SETTLE", "180")),
                   color=(.46, .51, .50)))
