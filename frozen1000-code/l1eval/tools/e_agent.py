"""Level 1 goal authoring by an agent for eval-format packages (fix VM, 2026-11-12).

    python3 e_agent.py KEYFILE PKG_DIR...     (sequential; one session per package, 45 min each)

Working folder = the package (scene.usda + original/, task_definition.json, doab/{task_rss.json,doab_info.json});
the agent writes only in <pkg>/doability/. Result: <pkg>/doability/DOABILITY_L1.md + goal.json + level1/."""
import json, os, sys, time
from pathlib import Path

sys.path.insert(0, str(Path.home() / "rss" / "rss_real2sim_pipeline" / "runner"))
import runner  # noqa: E402

PROMPT = """# Doability Level 1 in Isaac Sim for an eval-format package: is the task's goal a valid, stable state that its checks recognise?

You are in an eval package folder: `scene.usda` (the Isaac stage; it sublayers `original/native_package/`),
`task_definition.json` (the native task: `success_conditions.all_scene_predicates`, object bindings), and
`doab/task_rss.json` (the same predicates converted to RoboSimStudio checks: each check has `predicate`/`pred_args`)
plus `doab/doab_info.json` (object -> body prim, world origins, region geometry and how each region was derived).
The toolkit is `~/rss/isaac_doab/` (read `doab_eval.py`'s header: how every check is measured -- containment of a
rigid object tests its ORIGIN point against the region box).
Deadline: {deadline} ({minutes} minutes). A scripted attempt already failed: {scripted}

## What to do
1. Read the task, the checks and doab_info (support/container geometry, region boxes in world-axis offsets from the
   frame body's origin). Get true geometry from scene.usda where needed (python with `from pxr import Usd` under
   `~/rss/isaac/bin/python`).
2. Write `doability/goal.json`: `{{"poses": {{object_name: [x, y, z, qx, qy, qz, qw] or [x, y, z]}}, "joints": {{}},
   "mechanisms": {{}}}}` (object names as in doab_info "objects") -- every object where the task leaves it, resting
   (not floating, not interpenetrating anything: check neighbours, other items already in the container, walls).
3. Run (about 1 min):
   `~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle . --task doab/task_rss.json --info doab/doab_info.json --goal doability/goal.json --out doability/level1`
   Read `doability/level1/level1_result.json`; fix poses and re-run when a check fails because of where you put
   something (at most 5 runs). Do not change what a check means.
## Verdict: `doability/DOABILITY_L1.md`, first line one of GOAL VALID / SCENE DEFECT / CHECK DEFECT / NOT SHOWN
(as defined: SCENE DEFECT = the goal cannot exist in this scene, with the measurement; CHECK DEFECT = the goal is
physically fine but a converted check is wrong -- say exactly which and why), then the per-check numbers.
## Rules
Write only in `doability/`. Do not edit the package, doab/, or the toolkit. Plan the whole goal at once.
"""


def main():
    key = Path(sys.argv[1])
    for pkg in sys.argv[2:]:
        p = Path(pkg).resolve(); (p / "doability").mkdir(exist_ok=True)
        if (p / "doability" / "DOABILITY_L1.md").exists():
            continue
        req = json.loads((p / "requalify.json").read_text())
        scripted = json.dumps(req.get("candidates"))[:400]
        deadline = time.time() + 45 * 60
        prompt = PROMPT.format(deadline=time.strftime("%H:%M:%S %Z", time.localtime(deadline)), minutes=45, scripted=scripted)
        logs = p / "doability" / "logs"; logs.mkdir(exist_ok=True)
        (logs / "prompt.txt").write_text(prompt)
        env = runner.base_env(0); env["PYTHON"] = str(runner.REPO / ".venv" / "bin" / "python")
        runs = runner.run_agent(f"{p.name}__l1agent", "claude", key, p, env, logs, prompt, deadline, mode="doability")
        d = p / "doability" / "DOABILITY_L1.md"
        res = {"pkg": p.name, "verdict": d.read_text().splitlines()[0] if d.exists() else "(no verdict)",
               "cost_usd": sum((r.get("cost_usd") or 0) for r in runs or [])}
        (p / "doability" / "agent_result.json").write_text(json.dumps(res, indent=1)); print(json.dumps(res), flush=True)


if __name__ == "__main__":
    main()
