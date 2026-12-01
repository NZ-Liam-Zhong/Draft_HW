"""Extra stage-1 check: parts held only by a mechanism to a static part (the world side), in both orders."""

import robosimstudio as rss

scene = rss.Scene(cell="void", name="mechanisms_world", physics=rss.MUJOCO_500HZ)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.35, 0.3, 0.02)))
scene.add(rss.slab(name="wall", at=(0.0, 0.25, 0.2), half=(0.3, 0.01, 0.2)))
# a 40 g sign glued to the wall's face, 15 cm up: only the glue holds it
scene.add(rss.box(name="sign", half=(0.04, 0.003, 0.03), at=(0.0, 0.237, 0.15), mass=0.04))
scene.add(rss.join("sign_glue", "wall", "sign", break_force=5.0))
# a 30 g hook snapped onto the wall, named the other way round (static side second)
scene.add(rss.box(name="hook", half=(0.01, 0.006, 0.01), at=(0.15, 0.234, 0.25), mass=0.03))
scene.add(rss.snap("hook_snap", "hook", "wall", break_force=3.0))
