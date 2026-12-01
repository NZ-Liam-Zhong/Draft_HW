# Level 2: floating grippers do the task, by contact only

```
OMNI_KIT_ACCEPT_EULA=YES ~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py \
    --bundle <scene>/isaac --twin <scene>/twin --routine routine.py --out <dir> \
    [--grippers 1..4] [--record [--camera ego|side|view34]] [--max-seconds 300] [--max-force 15]
```

Writes `<dir>/level2_result.json` (`checks[{check,value,pass,detail}]`, `pass`, `finite`, `embodiment`, `grippers`,
`wall_s`, `routine_ok`, `budget_exceeded`, `mechanisms`), `level2_log.json` (each command, initial and final poses,
how far each body moved) and `doab_gripper_layer.usda` (the added layer, for audit). With `--record` it also writes
`take.mp4` (640x480, 15 fps).

**Eval packages (no twin):** `--bundle <pkg> --task <pkg>/doab/task_rss.json --info <pkg>/doab/doab_info.json`.
Checks come from task_rss.json and object names from doab_info.json, at 120 Hz. `pick_place_eval.py` is a generic
pick-and-place routine for these packages; set `L2_TASK=<task_rss.json>`.

**Mechanisms (`mech_runtime.py`, every physics step):**
* Seals and snaps re-form when their parts come within tolerance.
* Screws:
  * seat: threaded -> seated at the seat depth, once the bolt has turned in for that depth.
  * crack: seated -> threaded when PhysX breaks the weld while the bolt turns in the loosening direction. Over-tightening re-welds instead.
  * unthread: threaded -> loose at travel_m.
  * thread: loose -> threaded when the bolt is back on the axis.
* Latches use the exporter's own controller.

## Rules the harness enforces
* `scene.usda` is opened as is and never saved. The grippers live under `/World/Doab` in a separate anonymous layer.
* The API cannot set object poses or velocities, add joints, or change scene prims. Objects move only through
  gripper contact. The only scene state written at run time is the mechanism runtime enabling or disabling the
  scene's **own** seal/snap joints (see `mech_runtime.py`).
* After the routine (or when `--max-seconds` / `--max-wall` runs out), every gripper opens and moves straight up,
  then to its parked pose. Physics then runs for max(hold_s)+0.5 s, and `doab_eval` samples every task check every
  0.05 s over that window. The mechanism runtime keeps running every step.

## Gripper
Sized like a Robotiq 2F-85: 85 mm stroke, 22x12x56 mm pads (friction 1.0), 70x140x50 mm palm. The palm is a
kinematic body that moves to the commanded pose every physics step. The two fingers are dynamic bodies on
prismatic joints. Closing is position-controlled with a force limit: the fingers close at 0.15 m/s until the pads
stall, then squeeze with `force` N per finger, and are kept centred like the 2F-85 linkage.
**Gripper frame** = TCP (between the pads, 15 mm above the tips). The identity quaternion (xyzw) points the fingers
**down** (approach -Z) with the jaws opening along world **Y**. `yaw_quat(deg)` turns the gripper about Z.
To grasp across a box's local Y, use `yaw_quat(quat_yaw_deg(box_quat))`.

## Routine API (globals of routine.py)
| | |
|---|---|
| `grippers[i]`, `g` = grippers[0] | 1-4 grippers (`--grippers N`) |
| `g.move_to(pos, quat=None, speed=0.2, wait=True)` | straight-line Cartesian move with min-jerk timing (`speed` = mean m/s). It blocks, and other grippers' queued moves keep advancing |
| `g.move_to(..., wait=False)` | queue the move and return at once |
| `run_until_done(grippers=None)` / `world.run_until_done` | step until those grippers are idle |
| `parallel([(g0, pos, quat, speed), (g1, pos, ...)])` | queue several moves and wait for all of them |
| `g.open(width=0.085, wait=0.4)`, `g.close(wait=0.6, force=None)` | `wait=False` = non-blocking |
| `g.wait(s)`, `g.busy`, `g.stop()`, `g.tcp()`, `g.width()`, `g.holding()` | |
| `world.step(n)`, `world.wait(s)`, `world.t` | |
| `world.pose(name or path)` -> (xyz, xyzw), `world.bbox(name)` -> (lo, hi) | read-only true state |
| `world.points(name)` | world collision points; a deformable's current simulated points (doab_eval) |
| `world.regions`, `world.in_region(obj, region)`, `world.region_world(region)` | RegionSpecs from twin/scene.py |
| `world.overlap(center, half)`, `world.path_clear(p0, p1, half, ignore)` | PhysX scene queries for planning |
| `world.mechanism_state(name)` | e.g. a seal `open`/`closed` |
| `log(...)`, `yaw_quat`, `quat_yaw_deg`, `math` | |

**Start poses.** The grippers start parked 0.30 m above the highest dynamic object, around the objects' centre
(1: centre; 2: y +/-0.25; 3: y -0.3/0/+0.3; 4: x/y +/-0.2/0.25). Move from there. Plan the path with
`world.path_clear`. The scene's own robot arm stays in the scene as an obstacle. In the box scene it reaches
z ~0.8 m near the basket.

## Palm rules: strict (default) and relaxed
`--palm-rule strict|relaxed` picks which one sets `valid`. Every result records `palm_rule`, both `valid_strict` and
`valid_relaxed`, and the reasons under each (`invalid_reasons_strict` / `invalid_reasons_relaxed`).
* **strict:** the palm must not touch any scene body.
* **relaxed:** the palm may touch dynamic bodies, with the same limits as the fingers. Palm contact force comes
  from PhysX contact reports on the kinematic palm (`palm_force_peak_n`, `palm_force_violations`). It must stay
  <= max(60 N, 5x the body's weight) over any 0.1 s window, and closing speed <= 0.3 m/s. PhysX reports no
  force between the kinematic palm and static or kinematic bodies, so those, and deformables, are judged by
  overlap depth instead: < 2 mm is allowed.

Runs from before 2026-11-13 logged no palm contact forces, only overlap. `valid_relaxed` cannot be recomputed
from them; replay their routines instead (e.g. `~/rss/replay_l2a.sh`).

## Single operation (level2op) and start states
`--start-state FILE` applies a Level 1 goal-format JSON (`poses`/`joints`/`mechanisms`) to the session layer
before the run. `~/rss/op_start.py TWIN BUNDLE K GOAL --out FILE [--l2a DOAB_DIR]` builds it for operation group K
(group_ops autoscore order):
* K's own objects stay at their START pose and state.
* Each other operation counted as already done gets its Level 1 goal pose/state. "Done" = the operations before K
  in the scene's L2a `operations.json` order, else lower first-check index; `--done j,...` overrides.
* Staging one of K's objects next to its target (e.g. a screw at the hole mouth, unthreaded) is allowed only if
  picking/placing that kind of object was shown elsewhere in the same scene. Pass
  `--stage NAME=x,y,z,qx,qy,qz,qw --shown-by J`; group J must pass in the scene's best valid L2a run, and J != K.

The operation passes when a check of group K passes in a valid run. The queue file comes from
`plan_level2op.py`, and `dqq.py --level level2op` runs it (one `sid<TAB>K` per line, 25 min per session).
Results go to `~/rss/doab_level2op/<sid>__g<K>/result.json` and `gs://.../from_gcp/doability_level2op/`.

## Validity: palm-contact monitor
The palm is kinematic. Every physics step (`--palm-check-every`), the harness checks whether each palm housing
overlaps any scene collider (anything outside `/World/Doab`). Finger contact is allowed. The result records
`palm_contacts` (steps, first_t, bodies, a lower bound on max penetration) and sets `"valid": false` with a reason
if a palm ever touched a scene body, including during the final park. In a routine, check
`world.palm_clear(g)` / `g.palm_contacts()`.

## Validity: finger-force monitor
PhysX contact reports on both finger bodies give the pad force (impulse/dt) every step. The run is set
`"valid": false` in two cases:
* A finger pushes a scene body with more than max(60 N, 5x the body's weight) for the **whole** of a 0.1 s
  window. Single-step solver spikes are ignored.
* A finger **closes** on a body faster than 0.3 m/s for 3+ steps. This is the relative velocity of pad and body
  at the contact points, along the contact normal, so carrying or rotating a held object is fine.

The result records `finger_force_peak_n` (the 0.1 s-sustained peak, which is what is judged),
`finger_force_raw_peak` with `finger_force_raw_peak_series` (single-step peak and the force around it),
`finger_violations`, and `invalid_reasons` (every reason, palm and fingers).

## Validity: deformables (cloth, soft bodies)
Rigid contact reports miss deformables, so every 5 steps the deformables' simulated points are tested against
each palm housing and finger pad. Any point within 1 mm of a palm counts as palm contact and makes the run invalid.
A pad closing on the points it touches at more than 0.3 m/s for 3+ samples is also invalid. Pad *force* on a
deformable is not measured (`deformable_contacts.pad_force_measured: false`). `deformable_contact_monitoring`
says whether the points could be read.

## Known limits
* Squeeze above ~25 N: the pads creep into light exported bodies (their depenetration velocity is capped at
  0.05 m/s). 15 N is the tested default (0.13 kg carton: no slip).
* The kinematic palm passes through static geometry, and its push on dynamic objects has no force limit
  (caught by the palm monitor). Fingers jointed to the palm can also shove objects hard when pushed into them.
* Fast combined rotation and translation while holding a long object can make it slip. Rotate in place, then move.
