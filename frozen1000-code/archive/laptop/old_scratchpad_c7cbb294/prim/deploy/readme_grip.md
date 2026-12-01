## Grip mode and force-limited press (harness, 2026-11-12)
* `close()` by default now **holds by position**: the jaws close at 0.15 m/s until both pads stop on something,
  then hold at the contact width minus min(force/k, 3 mm) per side. The old constant-force squeeze kept the target
  force/k inside the pads, so on light exported bodies (depenetration-capped) the pads crept in and could pass right
  through a small head or thin link (close ending at width ~0). `--grip-mode squeeze` (or `g.close(mode="squeeze")`)
  restores the old behaviour. Results record `grip_mode` and `grip_holds` (holds engaged per gripper).
  Measured: GX011288 bolt screw_in seated in 18 strokes (squeeze: 22-25, with the bolt pushed 5 mm through its gear);
  019fd5fb phone grip stopped at the phone edge (73.6 mm) instead of tunnelling to 30.7 mm.
* `g.press(direction, force, max_travel=0.01, speed=0.01)`: force-limited fingertip press/clamp. It advances the
  TCP until the pad contact force reaches `force`, then keeps regulating, without making the gripper busy, until the
  next move_to/stop(). `g.contact_force()` gives the pad force (N) of the last step. Limit: on light exported bodies
  the pads sink in before the force builds (Video_5753 seat: 3 N after 12 mm).
