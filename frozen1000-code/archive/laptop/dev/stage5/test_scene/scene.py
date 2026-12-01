"""Stage-5 mechanisms test scene: a printer's keys and mains lever, a charger in a laptop, a flex cable on a board.

* The printer (static) has a latching power key (``rss.button(latch=True)``: push-on push-off, 3 mm travel,
  4 N), a momentary sleep key (a round cap, 2 mm, 2.5 N) and a mains toggle lever on its top (``rss.switch``:
  0.6 rad throw, 0.04 N m to flip).
* A laptop (a free 1.2 kg slab) lies beside it with a USB-C charger plugged into its +x side
  (``rss.plug``, 4 N, pulled out along +x: ``insert_axis``).
* A phone's mainboard (static) with a flex cable's connector seated on it (``rss.plug``, 1.5 N, no axis: a
  snap-like seat, pulled up).

``physics=rss.MUJOCO_500HZ``.
"""

import robosimstudio as rss

scene = rss.Scene(cell="void", name="mechanisms_stage5", physics=rss.MUJOCO_500HZ)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.4, 0.3, 0.02), color=(0.55, 0.42, 0.3)))

# the printer and its controls (its top at z = 0.12)
scene.add(rss.box(name="printer", half=(0.12, 0.1, 0.06), at=(-0.15, 0.0, 0.06), static=True, color=(0.8, 0.8, 0.78)))
scene.add(rss.box(name="power_key", half=(0.008, 0.008, 0.003), at=(-0.1, 0.06, 0.1235), mass=0.005, color=(0.2, 0.7, 0.3)))
scene.add(rss.button("power", "power_key", on="printer", travel=0.003, press_force=4.0, latch=True))
scene.add(rss.cylinder(name="sleep_key", radius=0.006, half_height=0.003, at=(-0.1, 0.03, 0.1235), mass=0.004, color=(0.2, 0.3, 0.8)))
scene.add(rss.button("sleep", "sleep_key", on="printer", travel=0.002, press_force=2.5))
scene.add(rss.box(name="mains_lever", half=(0.003, 0.003, 0.012), at=(-0.2, 0.06, 0.132), mass=0.003, color=(0.8, 0.1, 0.1)))
scene.add(rss.switch("mains", "mains_lever", on="printer", throw=0.6, flip_torque=0.04, pivot=(0.0, 0.0, -0.012)))

# the laptop and its charger (the laptop's +x side at x = 0.3)
scene.add(rss.box(name="laptop", half=(0.15, 0.1, 0.01), at=(0.15, 0.0, 0.01), mass=1.2, color=(0.3, 0.3, 0.32)))
scene.add(rss.box(name="charger", half=(0.008, 0.005, 0.003), at=(0.308, 0.0, 0.01), mass=0.008, color=(0.95, 0.95, 0.95)))
scene.add(rss.plug("usb", "charger", "laptop", break_force=4.0, insert_axis=(1.0, 0.0, 0.0)))

# the mainboard and its flex cable's connector (the board's top at z = 0.004)
scene.add(rss.box(name="mainboard", half=(0.04, 0.03, 0.002), at=(0.0, -0.18, 0.002), static=True, color=(0.1, 0.4, 0.15)))
scene.add(rss.box(name="flex_head", half=(0.006, 0.004, 0.0008), at=(0.0, -0.18, 0.0048), mass=0.002, color=(0.85, 0.6, 0.2)))
scene.add(rss.plug("flex", "flex_head", "mainboard", break_force=1.5))

scene.add(
    rss.CameraSpec(name="overview", width=640, height=480, fov_y=50.0, eye=(0.0, -0.5, 0.35), look_at=(0.0, 0.0, 0.05))
)

if __name__ == "__main__":
    rss.view(scene.build())
