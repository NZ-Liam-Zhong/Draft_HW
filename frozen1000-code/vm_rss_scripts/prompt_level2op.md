# Doability Level 2 single operation (level2op) in Isaac Sim: do ONE operation, through contact

You are in a scene's working folder: `scene.py`, `task.json`, `REPORT.md`, `ref/` (RoboSimStudio source) and the
exported Isaac scene at `{bundle}`. Toolkit: `~/rss/isaac_doab/` -- read `level2/README.md` (routine API, gripper,
guards, start states) and the header of `doab_eval.py`. Earlier full-task attempts of this scene (Level 2a) are in
`doability/prev_level2a/` (routines, results, `operations.json` if any): reuse what worked.

Deadline: {deadline} ({minutes} minutes). This is a short, focused session.

## Your operation: group {group} -- {operation}
These checks (indices into `task.json` success.checks) are its instances; making ANY ONE of them pass is enough:
```
{checks_json}
```

## Start state (already built for you; do not change it)
`doability/start_goal.json` puts the scene in the state where the operations that come before this one are already
done (their Level 1 goal poses / mechanism states), while this operation's own objects stay at their start pose:
{start_meta}
The harness applies it with `--start-state doability/start_goal.json` (in a separate layer; `scene.usda` is never
changed). Look at it before planning (`world.pose`, `world.bbox`, `world.mechanism_state`).

## Do
1. Write `doability/routine.py` that performs this one operation with 1-4 floating grippers, contact only.
2. Run it (keep each run's folder):
   `~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py --bundle {bundle} --twin . --start-state doability/start_goal.json --routine doability/routine.py --grippers N --out doability/level2op_runK --max-seconds 600`
   Read `doability/level2op_runK/level2_result.json`: the group's checks, `valid_strict`, `valid_relaxed`,
   `invalid_reasons_strict` / `_relaxed`. Fix and re-run (up to 4 runs). On the best run add `--record --camera view34`.

## Rules (a run that breaks one is void)
- Objects move only through finger contact: no setting poses/velocities of scene objects, no welds/attach, no
  disabling collisions, no changing materials, masses, friction, solver settings, `scene.usda`, `task.json`,
  `scene.py`, `doability/start_goal.json` or the toolkit.
- Mechanisms change state only through the toolkit's mechanism runtime reacting to contact.
- Strict palm rule (the default and the headline): the palm never touches a scene body. Both rules are recorded on
  every run; the relaxed rule allows palm contact within the finger force/speed caps.

## Verdict
The driver scores your runs: PASS when, in a valid run (strict; relaxed is also reported), a check of group {group}
passes. Write `doability/DOABILITY_L2OP.md`: first line `OPERATION SHOWN` or `OPERATION NOT SHOWN`, then the run
folder, the check's value, the validity under both rules, and one paragraph on what blocked it if it failed.

## Mechanism primitives (use them)
For screws, nuts, snaps, hinges, drawers and buttons call the tested primitives in `~/rss/isaac_doab/level2/primitives.py`
(see "Primitives" in `level2/README.md`) instead of writing your own turning / pressing loops:
`import primitives as P` then e.g. `r = P.screw_out(g, world, "<screw mechanism>"); log(r)`. They take every parameter
from the manifest, keep the palm clear, and return `status` engaged / no_engage / stalled / needs_tool / guard:<reason>
with a reason. If one returns something other than engaged, log the result, report its reason in DOABILITY_L2OP.md and only
then try your own approach for that step. Use your own code for transport (pick and place) and for anything the
primitives do not cover.
