## Stage 5 additions to step 4b (draft; replaces the "Not available yet: ... device states (buttons, switches)" line)

   **Connectors in their ports** (a USB / charger plug in a phone or laptop, a phone's flex (ribbon) cable on its
   mainboard connector, a battery connector): build the plug as a free body seated where it sits and join it with
   `rss.plug(name, plug, socket, break_force=<N>, insert_axis=(x, y, z))` -- a snap whose states are
   `"plugged"` / `"unplugged"`: pulled out past `break_force` it is unplugged, pushed back home it is plugged
   again. `insert_axis` is the direction the plug comes OUT of the port, in the socket's own frame (a port on the
   socket's +x side: `(1, 0, 0)`); with it the plug only re-seats lined up on that axis. Leave it out for a
   connector pressed straight down onto its pad (a flex cable's connector: it lifts off +z, and any approach
   within 2 mm re-seats it). `break_force`: a USB-C plug ~10-20 N, micro-USB ~5-10 N, a flex connector ~1-3 N, a
   battery connector ~5-10 N; at least 3x the plug's weight. Build the plug touching the socket, not overlapping
   it (the port is not modelled as a hole). If the clip starts with it out, build it apart with
   `state="unplugged"` and `mated=(x, y, z, qx, qy, qz, qw)` (where it sits plugged, in the socket's frame).

   **Device controls** (a printer's power or sleep key, a machine's start / clamp button, a two-hand press's
   buttons, a copier's keys, a drill press's on/off lever): build the button's cap (or the lever) as its own small
   free body (`rss.box` / `rss.cylinder`, a few grams) where it stands at rest, on a STATIC device body, and add:
   - `rss.button(name, cap, on=<device>, travel=<m>, press_force=<N>)` -- a real slide with a spring: pushed in
     past 60 % of `travel` it is `"pressed"`, let out it is `"released"`. A push-on push-off key (a printer's
     power key, a latching e-stop or mushroom button) is `latch=True`: each press toggles `"off"` / `"on"`.
     `axis` is the way it is pushed in, in the cap's own frame (default `(0, 0, -1)`: pressed down; a key on a
     front panel facing -y is pushed along +y: `axis=(0, 1, 0)`). Name the states the task speaks of with
     `states=("idle", "clamping")` if `released`/`pressed` reads wrong. Travel: a tactile key 0.3-1 mm, a keyboard
     or printer key 2-4 mm, a machine's mushroom button 4-6 mm. Press force: a tactile key 1.5-3 N, a printer key
     3-5 N, an industrial button 5-15 N. Two-hand presses: two buttons, and the task checks both are pressed.
   - `rss.switch(name, lever, on=<device>, throw=<rad>, flip_torque=<N m>, axis=<hinge>, pivot=<point>)` -- a
     toggle lever (or rocker) on a real hinge between two stops with an over-centre spring: pushed past centre it
     snaps to the other stop. Build it at the stop of its initial `state` (`"off"` default, or `"on"`). `axis` is
     the hinge in the lever's own frame, pointing so that a right-hand turn goes off -> on; `pivot` the hinge's
     point in the lever's frame (its root: for a lever standing up from the panel, `(0, 0, -half_height)`).
     Throw ~0.4-0.7 rad; flip torque: a panel toggle ~0.02-0.05 N m, a machine's lever switch ~0.1-0.5 N m.
   The device must be static (a machine, a printer, a wall panel; `on=None` is the world); a button on a phone or
   any free body is not supported yet (say so in REPORT.md and fake nothing). Never make the cap or lever static,
   kinematic or welded: the joint is the mechanism. The cap and lever pass into their device (their contacts with
   it are off), so place them on its surface, not inside it. Needs `physics=rss.MUJOCO_500HZ`.
   In task.json, check device states with the same measure: `"measure": "mechanism_state"`,
   `"args": {"a": "<name>"}`, `"op": "=="`, `"value": "pressed"|"released"|"on"|"off"|"plugged"|"unplugged"`
   (or the names given in `states=`). A momentary button is only `pressed` while held; a task that needs "the
   machine was started" uses a latching button or a switch.
   Still not available (describe them in REPORT.md as a known limit): tying knots; buttons or switches on a moving
   body (a phone's side keys, a remote's buttons); rotary knobs and dials with detents; sliders.
