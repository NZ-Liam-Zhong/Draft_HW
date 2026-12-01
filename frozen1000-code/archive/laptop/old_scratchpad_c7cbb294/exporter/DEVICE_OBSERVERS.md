# Class 2: task mechanism names missing from the Isaac export (device / observer state) -- diagnosis + proposal

Scenes: egoinfinity__45889e3c (drill_press), egoinfinity__GX011587 (washer_1..5), egoinfinity__8b05e381 (elastic_band).
NOT prototyped end-to-end: these are history states, and Level 1 (goal pose + release) cannot show a history state, so a
prototype could only be verified by an operated run (Level 2 / scripted joint drive). Status: needs_decision.

## What is wrong
The scored state is computed by scene-local Python that runs inside RoboSimStudio's step loop; the exporter writes USD
physics only, so the name never reaches manifest.json and doab_eval reports it unmeasurable.

| scene | task check | where the state lives | inputs it reads | exported inputs? |
|---|---|---|---|---|
| 45889e3c | mechanism_state(drill_press) == powered_off_after_machining | twin/device_cycle.py `DeviceCycle.update(powered, feed_depth, omega, dt)` (pure Python, engine-free by design), driven by drill_model.py `_observe` | power rocker angle (> .275 rad = on), `feed_depth` prismatic q, spindle omega | yes: switch `power`, joints `feed_depth`, `spindle_rotation` |
| GX011587 | mechanism_state(washer_i) == stamped_and_ejected | twin/press_device.py washer process (imports warp + RSS entities) | washer body poses (seated test), ram z / velocity, cycle button | poses + buttons yes; but the ram is FORCE-DRIVEN by Python (`device_forces` warp kernel): in Isaac the press does not move at all |
| 8b05e381 | mechanism_state(elastic_band, loose_half_a) == bound | twin/measurements.py `band_metrics` (pure geometry: encirclement of every paper leaf + strain >= .003) | band rod points, paper-leaf particles | band yes (rod); leaves are deformables (points readable) |

Also seen in 8b05e381's manifest: 28 x "rod '<bundle>_cord_k' joined to '<bundle>': body not found, end left free" --
the hang-tag cords are attached to bundles that are deformables/custom specs, the exporter only joins rod ends to rigid
bodies, so every cord is exported loose (a separate exporter gap: rod-end attachment to a deformable).

## Proposed change (design; not deployed, not prototyped)
1. Spec side (robosimstudio): a device that publishes a scored state declares a PORTABLE observer:
   `rss.observer(name, module='device_cycle.py', cls='DeviceCycle', init={...}, inputs={'powered': ('switch','power','on'),
   'feed_depth': ('joint_q','feed_depth'), 'omega': ('joint_qd','spindle_rotation')}, state_attr='cycle_state')`.
   The module must be engine-free (numpy at most) -- device_cycle.py already is; press_device.py and measurements.py
   would need their state logic split out of the warp / sim code.
2. Exporter (rss_isaac_export/usd_export.py): copy each observer module into the bundle (`observers/`), and write
   manifest `observers: {name: {schema: 'rss-observer/1', module, cls, init, inputs (resolved to USD prim paths /
   joint paths), states, initial}}`.
3. Evaluators (isaac_doab doab_eval + level2 mech_runtime): load each observer, feed it the inputs from PhysX every
   physics step, and answer `mechanism_state(<name>)` from it; Level 1 goals may set `device_states` directly
   (level1.py already has the field), which only proves the end pose, not the history.
4. Forces: a Python-driven actuator (GX011587's ram) needs an exported drive (a PhysX joint drive or a runtime force
   hook in mech_runtime) or the press cannot cycle in Isaac at all -- that part is a scene/exporter feature, not just
   an observer.

Cheaper alternative for 45889e3c only: re-author the check on exported state with a sequence measure (like
printer_sleep's `sequence`): power on -> feed_depth >= .025 for >= .6 s while spinning -> feed_depth < .005 -> power off.
That needs a history-aware `joint_position` measure in doab_eval (not present today).

## Concrete form (2026-11-12, after the L1 triage): an `rss-mechanism/1` "device" handled by mech_runtime
Descriptor written by the exporter under /root/Mechanisms/<name> like any mechanism, e.g. for 45889e3c:

    {"schema": "rss-mechanism/1", "name": "drill_press", "type": "device", "initial_state": "unmachined_off",
     "states": {"unmachined_off": {}, "powered_on": {}, "machining": {}, "machined_in_bore": {},
                "machined_retracted": {}, "powered_off_after_machining": {}},
     "params": {"module": "devices/device_cycle.py", "class": "DeviceCycle",
                "init": {"bore_top": 0.905, "initial_tip": 0.925, "required_depth": 0.025, "required_cut_s": 0.6},
                "inputs": {"powered": {"mechanism": "power", "equals": "on"},
                           "feed_depth": {"joint": "/root/.../feed_depth", "value": "q"},
                           "omega": {"joint": "/root/.../spindle_rotation", "value": "qd"}},
                "update": "update(powered, feed_depth, omega, dt)", "state_attr": "cycle_state"}}

mech_runtime: a `_Device` unit imports the copied module, builds the class with `init`, reads the inputs every
physics step (joint q/qd from PhysX, other mechanisms' states from the runtime) and calls update; the mechanism's
state is `getattr(obj, state_attr)`. doab_eval's mechanism_state reads it from the runtime (Level 2) and, for a
Level 1 goal, from `goal.mechanisms[name]` (a history state cannot be shown by Level 1 -- report it as such).
GX011587's press needs the same plus its actuator: press_device.py drives the ram with a warp force kernel, so the
device must also export a drive (a prismatic joint drive commanded by the device when the cycle button is pressed),
otherwise nothing moves in Isaac. Its washer state logic has to be split from the warp/RSS code into an
engine-free module first (as device_cycle.py already is for the drill).
