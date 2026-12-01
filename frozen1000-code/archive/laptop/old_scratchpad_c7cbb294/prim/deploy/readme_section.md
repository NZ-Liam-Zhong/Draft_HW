
## Primitives (`primitives.py`): tested mechanism steps, call them instead of improvising
`import primitives as P` in routine.py (level2.py puts this folder on `sys.path`). Each takes the gripper handle,
`world` and a mechanism (or body) name; every parameter (axis, pitch, seat pose, thread length, triggers, joint axis
and limits) comes from the scene's manifest / stage, and grasp poses are picked by PhysX overlap queries so the palm
stays clear (strict rule). Each returns a dict: `status` = `engaged` | `no_engage` | `stalled` | `guard:<reason>`,
`reason`, `ok`, `t` (sim s used) and numbers (`history`, `plan`, `state`, ...). Log it.

| call | does |
|---|---|
| `P.screw_in(g, world, "thread_12")` | threaded -> seated: grips the head across its axis, turns 40 deg strokes along the pitch with a light push, regrasps, squeezes harder on slip (15 -> 40 N) |
| `P.screw_out(g, world, name, place=None)` | seated -> crack -> threaded -> loose (unthread), lifts it out along the axis and sets it beside the part. Nuts too (jaws pinch the flats) |
| `P.snap(g, world, "box_latch_1")` | swings a hinged part to its mated pose (hinge), then presses with the fingertips until the runtime reports joined |
| `P.hinge(g, world, body, target_angle)` | pushes a revolute body's far edge along its arc to a joint angle (rad, PhysX joint coords); if the push face is blocked, pinches the far edge and carries it (pull) |
| `P.slide(g, world, body, target)` | same for a prismatic body (drawer), joint position in m |
| `P.press(g, world, "electric_driver_button")` | presses a button/trigger along its manifest axis until its pressed state |
| `P.mechanisms(world)` | `{name: (type, state)}` |

`P.run(step, world=, grippers=, log=)` is the planner.py hook (mechanism_state check -> primitive).

Statuses: `engaged` | `no_engage` | `stalled` | `needs_tool` (head too low to pinch, under 1.8 mm) | `guard:<reason>`.
Extra calls: `P.hold(g2, world, body, away_from=pt)` pinches a part still while another gripper works on it;
`P.clamp(g2, world, body, force=20, away_from=pt)` presses it down with the fingertips (harness `g.press`);
`P.grip(g, world, force)` closes WITHOUT pad creep. The plain `g.close()` keeps squeezing, so on light exported
bodies the pads sink in and can pass right through a small head or thin link (close ends at width ~0). grip() stops
the jaws at the contact width minus force/K and holds them there by position.

Tested 2026-11-12 (Isaac 6.2, mech_runtime b5715ad3): screw_in GX011288 thread_12 engaged and seated, valid_strict
(25 strokes, 39 sim s, peak finger 24 N, auto tilt 30 deg to clear the cover). Known limits:
* loose screw: screw_in grips it, centres it on the axis and carries it to the thread start; with mech_runtime
  1efcec47 the `thread` event catches it where it is (no more 12 mm snap to a stale carrier).
* heads less than 1.8 mm proud (phone screws, reka M-screws at 1.5 mm) -> `needs_tool`.
* screw_out needs the part holding the screw to stay put. On Video_5753 every weld cracks once the seat turns, and
  `hold` found no pinchable edge on the seat pan; the primitive returns `stalled` when the part moves over 1 cm.
* hinge/slide: world.pose IS live for articulation links (checked); the d678 lid is pinched but does not follow the
  carry (cause open). A closed flush drawer has no pinch or push face (`no_engage`).
* clamp on light exported bodies: the pads sink in before the force builds (Video_5753 seat: 3 N at 12 mm).
