"""crease suite case (evaluator 2, 2026-11-14): run the toolkit level1.py on raw_7543 (fixer 1zb exporter e967b220
bundle, crease marks on 5 sheets) with fixer 7b goal GOAL (flaps opened ~110 deg, or 8-10 deg under the yield).
Writes OUT json: creased_n (sheets level1 creased before attach), creased_paths, cardboard drift after the settle
(goal-shape p95 / max, m) -- the flaps springing shut moves their tips ~0.1 m; held open they stay near the goal."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path
py, tk, goal, out = sys.argv[1], Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4])
here = Path(__file__).resolve().parent
work = Path(tempfile.mkdtemp(prefix="crease_case_"))
try:
    shutil.copytree(here / "twin", work / "twin")
    env = {**os.environ, "OMNI_KIT_ACCEPT_EULA": "YES", "DOAB_NO_WARM": "1"}
    with open(work / "l1.log", "w") as log:
        subprocess.run([py, str(tk / "level1.py"), "--bundle", str(here / "isaac"), "--twin", str(work / "twin"),
                        "--goal", str(here / goal / "goal_open.json"), "--out", str(work / "l1")],
                       stdout=log, stderr=subprocess.STDOUT, env=env, timeout=2400)
    r = json.loads((work / "l1" / "level1_result.json").read_text())
    cr = r.get("creased") or []
    dd = (r.get("deformable_goal_drift") or {}).get("cardboard_box") or {}
    res = {"pass": True, "checks": [], "creased_n": len(cr), "creased_paths": sorted({c.get("path") for c in cr}),
           "drift_p95_m": dd.get("p95_m"), "drift_max_m": dd.get("max_m"), "error": r.get("error"),
           "deformable_goal_errors": bool(r.get("goal_errors")),
           "goal_shape": r.get("deformable_goal_shape"), "vs_written": r.get("deformable_goal_vs_written")}
    out.write_text(json.dumps(res, indent=1))
    print("CREASECASE", json.dumps(res))
finally:
    shutil.rmtree(work, ignore_errors=True)
