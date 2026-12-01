# rss_mechanisms

Runtime state machines for RoboSimStudio mechanisms (joins, snaps, screws, seals, sticks, plugs, buttons,
switches). The same
logic runs inside RoboSimStudio (Newton / MuJoCo) and inside Isaac Sim 6.2 (PhysX); only the adapter differs.
Pure Python, no dependencies (Python >= 3.8); simulator modules are imported only by their adapter.

## The descriptor

Each mechanism is an `rss-mechanism/1` descriptor (`MECHANISM_SCHEMA.md`): two bodies, named states with
their joints, an initial state, an optional break (`from_state -> to_state`, force/torque), triggers
(`snap`: tolerances and hysteresis) and `params` (`rel_pose` = mated pose, body b in body a's frame).
In an exported USD it is the customData `rss:mechanism` of the Scope `/root/Mechanisms/<name>`, and the state
joints are UsdPhysics joints under it; `manifest.json` lists the same descriptors under `"mechanisms"`.

```python
from rss_mechanisms import parse, load_from_stage, load_from_manifest   # DescriptorError on bad input
```

## Types

- `join`: `break.from_state -> break.to_state` when a joint breaks; never re-joins.
- `snap`: breaks like a join; `separate -> snapped` when the relative pose is within `pos_tol_m` /
  `rot_tol_rad` of `params.rel_pose`, but only after the parts first moved farther than `release_pos_tol_m`
  (hysteresis). The re-formed joint is anchored at the mated pose.
- `screw`: `seated` -> `threaded` when the seated joint breaks (PhysX `breakTorque` = the crack torque);
  `threaded` -> `loose` past `thread_len_m` (or `strip`: a threaded joint broke); `threaded` -> `seated` when
  turned back in to within `triggers.seat.travel_m` of the seat; `loose` -> `threaded` when brought back onto
  the axis at the thread entry, after first getting clear of it (hysteresis). It reads the screw's travel /
  lateral offset / tilt / turn (unwrapped tick to tick: under half a turn a tick) off the two bodies' poses;
  the simulator holds the helix (Isaac: revolute + prismatic + rack-and-pinion on a carrier body). Entering
  `threaded` it re-anchors the turn joint on the axis and the always-on slide (`params.carrier.joints`) where
  the carrier is, so the gear, re-created on enabling, starts from zero.
- `seal`: a bag's mouth, held at `params.points` places, each a snap on its own pair of strips: a point opens
  when PhysX breaks its joint (`breakForce` = the per-point peel force), and closes when its top strip is brought
  back within `triggers.close` tolerances of `points[k].rel_pose` after having got `release_pos_tol_m` clear; the
  joint is anchored where the strips are and drawn to the closed pose over `params.zip_in_s`. The seal is `closed`
  while every point is (transitions are reported on that; each point's in `machine.log`). While `open` the points
  still closed keep their joints on.
- `stick`: a label on a body: passive (PhysX attachments do not break); `ctl.set_state(name, "peeled")` disables
  its attachments (adapter `set_attachment_enabled`), `"stuck"` enables them.

- `plug` (stage 5): a snap named `plugged` / `unplugged`, its trigger `triggers.plug`; with
  `params.insert_axis` (the way the plug comes out, in the socket's frame) it re-seats only lined up on it (within
  `pos_tol_m` sideways, no more than `pos_tol_m` short of home along it).
- `button` / `switch` (stage 5): a part on a joint that is on in every state (`params.joint`); nothing switches.
  The machine reads the part's coordinate off the two bodies' poses -- a button's depth along `params.axis`, a
  switch's turn about it -- and keeps the state: momentary `released` / `pressed` (`triggers.press`,
  `triggers.release`), latching `off` / `on` toggled each press (`triggers.toggle`), a switch `off` / `on` by the
  side of centre (`triggers.flip`, with hysteresis). A switch's PhysX joint has an angular drive and no
  over-centre spring: the controller sets its target (`adapter.set_drive_target`, to `params.isaac.target_on_rad`
  / `target_off_rad`) from the first tick and as it flips, so the lever snaps through to its stop.

`ctl.set_state(name, state)` puts any mechanism in a state now (a scripted peel or reset).

Guarantees (a seal aside, whose closed points keep their joints while it is open): at most one state's joints are enabled (exactly one when both bodies exist); a joint is never
enabled while either body is missing or has a non-finite pose; when a state is entered its joints are
re-anchored (snap: mated pose; others: current poses) before being enabled. The initial state keeps the
exported frames.

## Use in an evaluation loop (Isaac Sim 6.2)

```python
from rss_mechanisms import Controller
from rss_mechanisms.adapters.isaac import IsaacAdapter

stage = ...                                   # the exported stage, attached to PhysX
ctl = Controller.from_stage(stage, IsaacAdapter(stage))
for each control tick:                        # after the physics step(s)
    ...step physics...
    ctl.step()                                # reads poses/breaks, switches joints
ctl.state("lid_snap")                         # "snapped" / "separate" / ...
ctl.event_log()                               # [{"time", "mechanism", "from_state", "to_state", "why"}, ...]
```

`IsaacAdapter` reads body poses from PhysX (`get_rigidbody_transformation`, not stale USD), learns of breaks
from PhysX `SimulationEvent.JOINT_BREAK` (plus a joint-frame residual backup), and writes
`physics:jointEnabled` / `physics:localPos0` / `physics:localRot0`. A joint with customData `rss:drive_damping`
gets that drive damping while enabled and 0 while disabled (omni.physx keeps a disabled joint's drive acting);
a joint between other bodies than the descriptor's two is anchored with those where they are now; gear joints
have no frames and are left alone. Time defaults to the summed PhysX step dt
(`time_fn=` to override). `scripts/isaac_smoke.py` is a runnable end-to-end example.

In RSS, `adapters/newton_rss.py` is the interface the RSS side fills (weld equality rows:
`equality_constraint_enabled` / `equality_constraint_relpose` + `notify_model_changed`). Any other simulator:
implement `adapters.base.Adapter` (`body_pose`, `joint_broken`, `set_joint_enabled`, `set_joint_frames`,
`now`). `adapters.fake.FakeAdapter` is an in-memory one for tests.

## Versioning

`rss_mechanisms.__version__` (semver) versions the runtime; `rss_mechanisms.SCHEMA` is the descriptor format it
reads (`rss-mechanism/1`). The exporter records the runtime version it was built against in `manifest.json`
(e.g. `"mechanisms_runtime": "<__version__>"`), so an evaluation platform can check it imports a compatible
version. A new descriptor format gets a new schema string; the parser rejects unknown ones.

## Tests

```
python3 -m pytest tests          # or: python3 -m unittest discover -s tests
PYTHONPATH=. <isaac python> scripts/isaac_smoke.py --gpu N   # on a GPU host, needs OMNI_KIT_ACCEPT_EULA=YES
```
