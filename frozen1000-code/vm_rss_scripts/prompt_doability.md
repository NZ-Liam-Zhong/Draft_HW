# Doability: show this task can be completed in this scene (embodiment-agnostic)

You are in a finished simulation twin: `scene.py` (the scene), `task.json` (the task and its success checks),
`REPORT.md` (how the scene was built), `ref/` (the source clip's frames). The live page for this scene is
already running; drive it with `./ctl` from this folder (read `../../AGENTS.md` and `../../REFERENCE.md`,
sections "./ctl" and "Acting", before you start).

**The question is whether the task can physically be done in this scene -- not whether a particular robot can
do it.** Any embodiment may be used. You will answer it at two levels and leave evidence anyone can re-run.

Deadline: {deadline} ({minutes} minutes). Stop at the deadline with whatever verdict you have.

## Work fast: every tool call costs a round trip

- **Read everything you need in one call.** One `./ctl eval - <<'PY' ... PY` that prints every object's pose,
  size, joints, mechanism states and grasp-relevant geometry as one JSON block; save it to `doability/state.json`.
- **Plan offline, then run long.** Write a whole routine and play it with one `--wait` call; do not step a few
  frames at a time and look after each.
- **Batch the checking.** One call runs the routine and then `doability_check()` and prints both.
- **Try variants in parallel, not in turn**, when a grasp, approach or insertion offset is uncertain: the fleet
  (`robosimstudio_bench/envs/fleet.py`) steps many copies of a world together; replay the best on the page.
- Keep your messages short; spend tokens on the plan and the code.

## Checking success (both levels)

Write `doability/check.py`: it reads `task.json` and measures every success check on the current sim state
(`./ctl eval - < doability/check.py` then `./ctl eval "doability_check()"`), returning per check: name, measured
value, threshold, pass. Measure exactly what the check says, on the bodies it names; when a check's definition
is unclear, say so in the report instead of choosing the reading that passes. Every check must pass as written,
including any hold time.

## Level 1 -- goal state (fast)

From `./ctl reset`, put every task object into the goal configuration the task describes (setting poses
directly is allowed at this level only), open/close/latch mechanisms into their goal state through their own
joints or state API, then let physics run for at least 2 s with nothing holding anything. Pass if every check
passes and holds, and nothing is falling, interpenetrating or exploding. This shows the goal is a valid, stable
state that the checks recognise. Save `doability/level1.py`, `doability/level1_result.json`, and a snapshot
(`./ctl snapshot --note level1`) of the settled goal state.

If Level 1 fails because the goal itself is impossible in this scene (a part cannot fit, a container is too
small, a mechanism cannot reach its goal state), that is a `SCENE DEFECT`: measure and report why, and stop.

## Level 2 -- reach the goal through contact, with any embodiment

From `./ctl reset`, bring the task about **only through physical contact** by an embodiment of your choice:
- a **free-floating gripper** (no arm): a parallel gripper or a suction cup from `./ctl catalog grippers`, driven by
  position targets or forces; or
- any robot from `./ctl catalog robots`, mounted wherever it works best; or
- the scene's own arms, if they suit the task.
Put the embodiment in `doability/scene_doab.py`, which imports/execs `scene.py` and only **adds** the
embodiment -- it changes nothing that `scene.py` builds. Serve it with `./ctl quit` then
`./ctl up --port $(cat .page_port) --scene doability/scene_doab.py`.

Allowed at Level 2: full knowledge of the true state, any planning (grasp poses from true geometry, waypoints,
slow careful motion), retries, several embodiments in turn, several grippers for several objects.
Not allowed at Level 2: setting any task object's pose or velocity, attaching an object to the gripper by code
(no welds, no fixed joints, no "attach" helpers), disabling collisions, or changing any material, mass,
friction, solver setting or check.

Budget: up to 4 attempts at Level 2 (an attempt = a full run from reset after you change the plan). Record the
final successful (or best) run: `--record doability_take --camera <scene camera>` (keep that name).

## Never (either level)

Do not edit or save `scene.py`, `task.json`, `assets/` or `REPORT.md`. Write only in `doability/`.

## Deliverables (in `doability/`)

- `level1.py`, `level1_result.json`; `scene_doab.py`, `routine.py` (re-runnable from reset), `check.py`,
  `level2_result.json` (per-check results, embodiment used, attempt number).
- The take: `run/doability_take.mp4`.
- `DOABILITY.md`: verdict on the first line, one of
  `DOABLE (level 1 + level 2, <embodiment>)`, `GOAL VALID (level 1 only; level 2 not shown within budget)`, or
  `SCENE DEFECT`; then the per-check numbers for each level, what you tried, and for a defect exactly what in the
  scene makes the task impossible, with the measurement that shows it.

Be honest: "not shown within budget" is a valid result. A pass that relied on anything not allowed is a failure
of the test, not of the scene.
