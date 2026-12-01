# Doability Level 2 in Isaac Sim: reach the task's goal through physical contact, with any embodiment

You are in a scene's working folder: `scene.py`, `task.json`, `REPORT.md`, `ref/` (the RoboSimStudio source) and the
exported Isaac scene at `{bundle}` (`scene.usda`, `manifest.json`). The benchmark ships the Isaac scene; this test
runs there. Level 1 already showed the goal state is valid in Isaac: {level1}
Toolkit: `~/rss/isaac_doab/` -- read `level2/README.md` (the routine API) and the header of `doab_eval.py` (how
each check is measured) before you start.

Deadline: {deadline} ({minutes} minutes). Stop at the deadline with whatever verdict you have.

## What to do
Write `doability/routine.py` that brings the task about from the scene's start state using 1-4 free-floating
parallel grippers (the harness adds them; they move by commanded poses and can move at the same time -- e.g. one
holds a bag's mouth open while another inserts, or two act bimanually). Plan from the true geometry
(`world.pose/bbox/points`, the Level 1 goal poses in `doability/goal.json` when present), then run:

`~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py --bundle {bundle} --twin . --routine doability/routine.py --grippers N --out doability/level2 --max-seconds 600`

Read `doability/level2/level2_result.json` (every success check measured over its hold window after the
routine, grippers parked). Fix the routine and re-run; up to 5 runs. On the final (best) run add `--record`
so `take.mp4` is written.

Work fast: plan the whole routine before the first run; each run costs minutes of Isaac time and runs wait for a
free Isaac slot on this machine.

## Rules (a pass that breaks one is void)
- Objects move only through contact with the grippers: no setting poses or velocities of scene objects, no welds,
  fixed joints or attach helpers, no disabling collisions, no changing masses, materials, friction or solver
  settings, no editing `scene.usda`, `task.json`, `scene.py` or the toolkit. The harness adds grippers only.
- Mechanisms (seals, snaps, screws, buttons) change state only through the toolkit's mechanism runtime reacting to
  contact (e.g. pressing a seal's lips together closes it).
- Every check must pass as written, including its hold time.
- The palm is kinematic (it would pass through anything): only the FINGERS may touch scene objects. Never push,
  scoop or press with the palm, and never move it through static geometry; plan clear paths (`world.path_clear`).
  The harness records palm contacts; a run where the palm touched a scene body is void.

## Practical notes (from the harness tests)
- Grip force: default 15 N (pads sink into objects above ~25 N); enough for light parts.
- Rotate in place before translating; fast rotation while moving makes long parts slip.
- The scene's own robot arms are real obstacles (about z 0.8 m in some scenes): route transits above/around them.
- Record with `--camera side` (or `view34`) if the ego camera does not show the goal area.

## Verdict: `doability/DOABILITY_L2.md`, first line one of
- `DOABLE (<n> grippers)` -- every check passed after the routine;
- `PARTIAL k/n` -- k of n checks passed in the best run (name the ones that failed and why);
- `NOT SHOWN` -- nothing close within the budget (say what blocked you: grasp, reach, deformable handling...).
Then the per-check numbers of the best run and a one-paragraph description of the routine.
