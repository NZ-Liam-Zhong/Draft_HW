# A hand-held drill on the table with a trigger (momentary button) and a direction slider (switch),
# and a breaker with its toggle (switch), both free bodies. Test scene for buttons/switches on moving devices.
import robosimstudio as rss

scene = rss.Scene(cell="void", physics=rss.MUJOCO_500HZ)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.35, 0.3, 0.02)))
# the drill: a 0.9 kg body lying on the table, its trigger on its front face (+x), pushed in along -x
scene.add(rss.box(name="drill", half=(0.08, 0.03, 0.04), at=(0.0, 0.0, 0.04), mass=0.9))
scene.add(rss.box(name="trigger", half=(0.003, 0.008, 0.01), at=(0.083, 0.0, 0.04), mass=0.004))
scene.add(rss.button("drill_trigger", "trigger", on="drill", travel=0.004, press_force=6.0, axis=(-1.0, 0.0, 0.0)))
# its direction lever on top, a 3 g toggle hinged about y at its root
scene.add(rss.box(name="dir_lever", half=(0.003, 0.003, 0.008), at=(-0.04, 0.0, 0.088), mass=0.003))
scene.add(rss.switch("drill_reverse", "dir_lever", on="drill", throw=0.5, flip_torque=0.03, pivot=(0.0, 0.0, -0.008)))
# a breaker (a free 80 g block) with its toggle on top, to be flipped in the hand
scene.add(rss.box(name="breaker", half=(0.0125, 0.04, 0.03), at=(0.0, 0.18, 0.03), mass=0.08))
scene.add(rss.box(name="breaker_toggle", half=(0.004, 0.004, 0.01), at=(0.0, 0.18, 0.07), mass=0.002))
scene.add(rss.switch("breaker_on", "breaker_toggle", on="breaker", throw=0.6, flip_torque=0.02, pivot=(0.0, 0.0, -0.01)))
