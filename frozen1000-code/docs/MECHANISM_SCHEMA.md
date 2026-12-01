# rss-mechanism/1 -- the descriptor shared by RSS, the Isaac exporter and the runtime controller

One descriptor per mechanism (a join, snap, screw or seal between two parts).

## In RSS
A `MechanismSpec` (stage 1: `rss.join`, `rss.snap`) names two entities/bodies, an initial state, and break
values. RSS builds every state's constraint (MuJoCo weld equality rows) and enables only the initial state's.

## In the exported USD
- A Scope `/root/Mechanisms/<name>` with customData key `rss:mechanism` = the JSON descriptor below (a string).
- Each state's joints are USD physics joints under that Scope: `/root/Mechanisms/<name>/<state>_<n>`
  (stage 1: `UsdPhysics.FixedJoint`), `physics:jointEnabled` true only for the initial state's joints, local frames
  computed from the two bodies' exported start poses (so nothing jumps), `physics:breakForce` /
  `physics:breakTorque` authored when the descriptor has them (absent = unbreakable).
- `manifest.json` gets `"mechanisms": [<descriptor>, ...]`.

## The descriptor (JSON)
```json
{
  "schema": "rss-mechanism/1",
  "name": "lid_snap",
  "type": "join | snap | screw | seal",
  "bodies": ["/root/Objects/lid/...body prim", "/root/Objects/case/...body prim"],
  "initial_state": "snapped",
  "states": {
    "snapped":  {"joints": ["/root/Mechanisms/lid_snap/snapped_0"]},
    "separate": {"joints": []}
  },
  "break": {"force": 25.0, "torque": null, "from_state": "snapped", "to_state": "separate"},
  "triggers": {"snap": {"from_state": "separate", "to_state": "snapped",
                        "pos_tol_m": 0.002, "rot_tol_rad": 0.05, "release_pos_tol_m": 0.004}},
  "params": {}
}
```
- `type`: stage 1 implements `join` (glue/weld, may break) and `snap` (weld that re-forms when the parts are
  brought back within tolerance of the mated pose). `screw` and `seal` come later; keep the format open
  (`params` holds type-specific values, e.g. screw `axis`, `pitch_m`, `thread_len_m`).
- The mated pose is the bodies' relative pose at build time, stored as `params.rel_pose` =
  `{"p": [x,y,z], "q": [x,y,z,w]}` (body b in body a's frame).
- Exactly one state's joints are enabled at t=0: `initial_state`.

## Screws (`type: "screw"`, stage 3)
Body a is the part with the threaded hole (may be the world / a static collider), body b the screw (bolt, cap).
States `seated` / `threaded` / `loose`; travel is measured from the seat, out along the axis.

```json
{
  "type": "screw", "bodies": ["/root/Objects/block", "/root/Objects/bolt"], "initial_state": "seated",
  "states": {"seated":   {"joints": [".../seated_0"]},
             "threaded": {"joints": [".../threaded_turn", ".../threaded_gear"]},
             "loose":    {"joints": []}},
  "break": {"force": null, "torque": 0.05, "from_state": "seated", "to_state": "threaded"},
  "triggers": {
    "crack":    {"from_state": "seated", "to_state": "threaded", "torque_nm": 0.05},
    "unthread": {"from_state": "threaded", "to_state": "loose", "travel_m": 0.008},
    "seat":     {"from_state": "threaded", "to_state": "seated", "travel_m": 0.0003},
    "thread":   {"from_state": "loose", "to_state": "threaded", "pos_tol_m": 0.002, "rot_tol_rad": 0.08,
                 "entry_tol_m": 0.002, "release_pos_tol_m": 0.004},
    "strip":    {"from_state": "threaded", "to_state": "loose", "force_n": 40.0}
  },
  "params": {"rel_pose": {"p": [0, 0, 0.015], "q": [0, 0, 0, 1]},
             "axis": [0, 0, 1], "pitch_m": 0.00125, "thread_len_m": 0.008, "seated_depth_m": 0.008,
             "thread_friction_nm": 0.005,
             "carrier": {"body": ".../carrier", "joints": [".../threaded_slide"]},
             "isaac": {"gear_ratio_deg_per_m": -288000.0, "turn_damping_nm_s_per_deg": 1.39e-05}}
}
```
- `params.rel_pose`: the **seated** pose (b in a). `params.axis`: unit, in a's frame, pointing **out** of the hole;
  it passes through b's origin. `pitch_m`: travel per turn, right-handed (a positive turn about `axis` moves the
  screw out). `thread_len_m`: travel from seated to free; `seated_depth_m` = the same (the engaged length when
  seated). `thread_friction_nm`: the thread's friction torque.
- `break` is the crack: seated -> threaded when the seated joint breaks (`torque` = the crack torque; `force` =
  a pull that rips it out). `strip` (only with a break force): a threaded joint broke -> loose.
- `unthread`: threaded -> loose past `travel_m`. `seat`: threaded -> seated when turned in to within `travel_m`
  of the seat (once it has been out twice that). `thread`: loose -> threaded within `pos_tol_m` of the axis and
  `rot_tol_rad` of aligned, at travel <= thread_len + `entry_tol_m`, once it has first got `release_pos_tol_m`
  away from the entry/axis since it came free; it engages at most `seat.travel_m` inside the entry.
- In the exported USD (`/root/Mechanisms/<name>/`): `seated_0` (FixedJoint, `breakTorque` = crack torque,
  `breakForce` = break force), `carrier` (a rigid body on the axis: the screw's mass, no collider, no gravity),
  `threaded_slide` (PrismaticJoint a -> carrier along the axis, **always enabled**, not a state's joint: listed
  in `params.carrier.joints`, re-anchored where the carrier is when the screw engages), `threaded_turn`
  (RevoluteJoint carrier -> screw, angular damping drive; customData `rss:drive_damping` = its value while
  enabled, it is 0 while disabled) and `threaded_gear` (`PhysxPhysicsRackAndPinionJoint`, hinge = turn,
  prismatic = slide, `physics:ratio` = -360 / pitch [deg/m]).
- In RoboSimStudio a screw is three MuJoCo weld rows (seated; two `torquescale` 0 rows pinning two points of
  the screw's axis to the hole's axis, moved along it each control step by `pitch * turn / 2 pi`).
