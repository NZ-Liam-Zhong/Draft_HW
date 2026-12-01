"""Synthetic soft-body render test: a green sheet draped over a box, a textured sheet, a sponge, a rigid box."""
from pathlib import Path
import numpy as np
from PIL import Image
import robosimstudio as rss
from robosimstudio.core.render.finish import Finish

HERE = Path(__file__).resolve().parent
tex = HERE / "quad.png"
if not tex.exists():  # quadrants, read in USD st (t up): bottom-left red, bottom-right green, top-left blue, top-right white
    a = np.zeros((64, 64, 3), np.uint8)
    a[32:, :32] = (220, 30, 30); a[32:, 32:] = (30, 200, 30); a[:32, :32] = (30, 30, 220); a[:32, 32:] = (240, 240, 240)
    a[::8, :] //= 2; a[:, ::8] //= 2
    Image.fromarray(a).save(tex)

scene = rss.Scene(name="soft_synthetic")
scene.add(rss.box(name="block", half=(0.06, 0.06, 0.05), at=(0.0, -0.15, 0.05), color=(0.2, 0.3, 0.8)))
scene.add(rss.sheet(name="green_cloth", size=(0.3, 0.3), cells=(24, 24), at=(-0.15, -0.30, 0.16), color=(0.30, 0.60, 0.25)))
scene.add(rss.sheet(name="quad_cloth", size=(0.2, 0.2), cells=(16, 16), at=(-0.10, 0.08, 0.004), color=(0.9, 0.9, 0.9),
                    finish=Finish(roughness=0.8, texture=str(tex), uv_scale=(5.0, 5.0))))
scene.add(rss.sponge(name="pink_sponge", size=(0.10, 0.07, 0.035), cells=(10, 7, 4), at=(0.12, -0.02, 0.0), color=(0.9, 0.45, 0.6)))
scene.cameras = (rss.CameraSpec(name="top", width=640, height=480, fov_y=50, eye=(0.55, -0.05, 0.55), look_at=(0.0, -0.05, 0.03)),)
