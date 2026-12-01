# Doability Level 2a in Isaac Sim: demonstrate every distinct operation of the task once, through contact

You are in a scene's working folder: `scene.py`, `task.json`, `REPORT.md`, `ref/` (RoboSimStudio source) and the
exported Isaac scene at `{bundle}`. Level 1 showed the goal state is valid in Isaac: {level1}
A previous full-task attempt (Level 2) did not complete within its budget: {level2}
Toolkit: `~/rss/isaac_doab/` -- read `level2/README.md` (routine API, gripper, guards) and the header of
`doab_eval.py`. Earlier routines and results for this scene, if any, are in `doability/prev_level2/`.

Deadline: {deadline} ({minutes} minutes).

## Goal
Many tasks repeat one operation on identical parts (drive 14 identical bolts, remove 4 identical legs). The question
here is whether **each distinct operation** can be done physically in this scene; repetitions of an identical
operation are covered by Level 1 (the full goal state is valid) plus one demonstration.

1. Write `doability/operations.json`: group the task's checks (indices into `task.json` success.checks) into
   operations, `{"operations": [{"name": "...", "checks": [i, ...], "demonstrate": [i]}]}`. Only checks with the SAME
   measure, op, value and target, on geometrically IDENTICAL objects, may share a group; every check is in exactly
   one group; a unique part is its own group. Verify it:
   `~/rss/robosimstudio/.venv/bin/python ~/rss/group_ops.py verify . {bundle} doability/operations.json`
   Fix the grouping until it prints `"ok": true` -- the verifier decides, not you.
2. Write `doability/routine.py` that, from the scene's start state, performs one instance of every operation (the
   `demonstrate` checks), in an order that makes physical sense (e.g. remove the nut before pulling the bolt), with
   1-4 floating grippers, contact only. Run it:
   `~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py --bundle {bundle} --twin . --routine doability/routine.py --grippers N --out doability/level2a --max-seconds 900`
   Read `doability/level2a/level2_result.json`; fix and re-run (up to 5 runs; keep each run's folder: use
   `--out doability/level2a_runK`). On the best run add `--record --camera side` (or `view34`).
3. If time remains after every operation is shown, extend the routine toward the full task.

## Rules (a run that breaks one is void, and the harness marks it `valid: false`)
- Objects move only through finger contact: no setting poses/velocities of scene objects, no welds/attach, no
  disabling collisions, no changing materials, masses, friction, solver settings, `scene.usda`, `task.json`,
  `scene.py` or the toolkit. The palm must never touch a scene body; finger forces stay realistic (the harness
  checks both).
- Mechanisms change state only through the toolkit's mechanism runtime reacting to contact.

## Verdict
The driver scores your runs with `group_ops.py score` (L2a = every operation's demonstrated checks pass in one
valid run). Write `doability/DOABILITY_L2A.md`: first line `ALL OPERATIONS SHOWN (k/k)` or `OPERATIONS SHOWN k/n`,
then a table of operations (name, demonstrated check, pass/fail, numbers), the best run's folder, and one paragraph
on what blocked any operation not shown.
