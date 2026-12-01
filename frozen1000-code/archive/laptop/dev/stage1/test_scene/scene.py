"""Stage-1 mechanisms test scene: a case with a lid snapped on, and a glued pair, on a table.

The lid weighs 50 g (0.49 N); its snap pops at 2 N, four times that. The glued pair's top block weighs 100 g
(0.98 N) and its glue lets go at 10 N.
"""

import robosimstudio as rss

scene = rss.Scene(cell="void", name="mechanisms_stage1", physics=rss.MUJOCO_500HZ)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.35, 0.3, 0.02), color=(0.55, 0.42, 0.3)))

# The case: an open box, 100 x 80 x 60 mm, and its lid sitting on the rim.
scene.add(rss.box(name="case", half=(0.05, 0.04, 0.03), at=(0.0, 0.0, 0.03), mass=0.4, color=(0.2, 0.35, 0.7)))
scene.add(rss.box(name="lid", half=(0.05, 0.04, 0.004), at=(0.0, 0.0, 0.064), mass=0.05, color=(0.85, 0.85, 0.9)))
scene.add(rss.snap("lid_snap", "case", "lid", break_force=2.0))

# Two blocks glued one on the other.
scene.add(rss.box(name="base_block", half=(0.03, 0.03, 0.02), at=(0.18, 0.0, 0.02), mass=0.3, color=(0.7, 0.3, 0.2)))
scene.add(rss.box(name="top_block", half=(0.02, 0.02, 0.015), at=(0.18, 0.0, 0.055), mass=0.1, color=(0.9, 0.7, 0.2)))
scene.add(rss.join("glue", "base_block", "top_block", break_force=10.0))

scene.add(rss.CameraSpec(name="overview", width=640, height=480, fov_y=50.0, eye=(0.45, -0.45, 0.4), look_at=(0.08, 0.0, 0.03)))

if __name__ == "__main__":
    rss.view(scene.build())
