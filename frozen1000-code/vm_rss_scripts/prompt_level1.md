# Doability Level 1 in Isaac Sim: is the task's goal a valid, stable state that its checks recognise?

You are in a scene's working folder: `scene.py`, `task.json`, `REPORT.md`, `ref/` (the RoboSimStudio source of the
scene) and `../isaac/` (the exported Isaac Sim scene the benchmark ships: `scene.usda`, `manifest.json`). The test
runs in **Isaac Sim**, on the exported scene, with the toolkit in `~/rss/isaac_doab/` (read its README and
`doab_eval.py` header first: how every check is measured).
{prior}
Deadline: {deadline} ({minutes} minutes).

## What to do
1. Read `task.json` (instruction, final_state, success.checks), `scene.py` (object sizes, regions, mechanisms) and
   `../isaac/manifest.json` (object names, body poses). Both use the same world frame.
2. Write `doability/goal.json`: `{"poses": {object: [x, y, z, qx, qy, qz, qw]}, "joints": {joint: value},
   "mechanisms": {name: state}}` -- every task object where the task leaves it, resting (not floating, not
   interpenetrating), mechanisms in their goal state. Compute poses from true geometry (sizes, region boxes,
   support tops); objects that the task does not move stay where they are (omit them).
3. Run it (one call, it takes ~1 min):
   `~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle ../isaac --twin . --goal doability/goal.json --out doability/level1`
   Read `doability/level1/level1_result.json`. Fix your goal poses and re-run if a check fails because of where
   you put something (at most 4 runs). Do not change what a check means to make it pass.
4. Also run `~/rss/isaac/bin/python ~/rss/isaac_doab/measure_start.py --bundle ../isaac --twin . --out doability/start`
   once: the checks at the start state (each should match its `holds_at_start`).

## Verdict: write `doability/DOABILITY_L1.md`, first line one of
- `GOAL VALID` -- every check passes and holds in Isaac with the goal state settled and nothing moving;
- `SCENE DEFECT` -- the goal cannot exist in this scene (a part cannot fit, a container is too small, a mechanism
  cannot reach its state): say exactly what, with the measurement;
- `CHECK DEFECT` -- the goal is physically fine but a check is wrong or cannot be measured (names a thing that does
  not exist, a threshold no real goal meets, a measure the toolkit returns as unmeasurable): say which and why;
- `NOT SHOWN` -- none of the above within the budget.
Then the per-check numbers of your final run.

## Rules
Write only in `doability/`. Do not edit `scene.py`, `task.json`, `../isaac/` or the toolkit. Keep tool calls few:
plan the whole goal in one go, run, read, fix.
