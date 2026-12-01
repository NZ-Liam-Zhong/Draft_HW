"""GX011574 probe: does the MPM pin heap rest IN the free (dynamic, shell-collider) wooden tray? Same tray, heap and
physics as the twin, nothing else. VARIANT env: free (the twin's) | static (same body, static=True)."""
import os, math
from pathlib import Path
from dataclasses import replace
import robosimstudio as rss
import tray_geometry  # the twin's hollow_tray entity
from robosimstudio_materials.mpm import ParticleMaterialSpec
A = Path(os.environ["TW"]) / "assets"
PIN = ParticleMaterialSpec(density=4600., young_modulus=1e15, friction=.55, yield_pressure=1e15, color=(.46, .51, .50))
physics = rss.GRANULAR_60HZ.with_backend('granular', rss.backend('mpm', voxel_size=.006, max_active_cell_count=262144, max_leaf_node_count=4096,
    max_lower_node_count=128, max_upper_node_count=32, project_outside=True, project_gap=.03))
scene = rss.Scene(cell='void', name='tray_probe', physics=physics)
scene.add(rss.slab(name='floor', half=(1, 1, .04), at=(0, 0, -.04), color=(1, 1, 1)))
x, y = .43, -.15
scene.add(rss.slab(name='box_stack', half=(.16, .145, .007), at=(x, y, .182 + .007), color=(1, 1, 1)))
scene.add(rss.slab(name='under', half=(.16, .145, .09), at=(x, y, .09), color=(1, 1, 1)))
static = os.environ.get("VARIANT", "free") == "static"
scene.add(rss.body(name='wooden_box', entity="hollow_tray", asset=rss.AssetSpec(path=str(A / 'wooden_tray.obj')), at=(x, y, .273), collider='shell',
    cavity=(-.141, -.126, .014, .141, .126, .09), mass=.58, friction=.65, color=(1., 1., 1.), static=static))
scene.add(rss.heap(name='metal_pins', size=(.260, .230, .047), at=(x, y, .291), material=PIN, particle_spacing=.004, containers=('wooden_box',),
    container_margin=.002, settle_frames=int(os.environ.get("SETTLE","180")), color=(.46, .51, .50)))
