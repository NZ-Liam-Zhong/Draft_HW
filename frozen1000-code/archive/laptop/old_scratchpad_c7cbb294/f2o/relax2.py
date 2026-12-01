"""fixer4c: settle a rope/cable goal by iteration. Each pass runs level1_diag on the goal, dumps the final rigid
poses, and replaces the goal poses of the bodies under --prefix (rope segments) with where they came to rest.
Stops when a pass is stable with all checks passing. Other goal entries are never changed.
    python3 relax.py --bundle B --twin T --goal G --out DIR --prefix /root/Rods/x/ [--iters 6]"""
import argparse, json, os, subprocess, shutil
from pathlib import Path
ap = argparse.ArgumentParser()
for a in ("--bundle", "--twin", "--goal", "--out"):
    ap.add_argument(a, required=True)
ap.add_argument("--prefix", action="append", required=True)
ap.add_argument("--iters", type=int, default=6)
ap.add_argument("--stop-motion", type=float, default=None, help="fixer2o: stop when stable and every prefixed body moved < this (m) after settle (checks ignored)")
ap.add_argument("--drop", action="append", default=[], help="goal pose keys (rope names) replaced by per-segment paths after pass 0")
ap.add_argument("--diag", default=str(Path.home() / "rss/fixes/fx4b_tools/level1_diag.py"))
a = ap.parse_args()
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
goal = json.load(open(a.goal)); gdir = Path(a.goal).resolve().parent
for f in gdir.glob("*.npy"):
    shutil.copy(f, out / f.name)
env = dict(os.environ, OMNI_KIT_ACCEPT_EULA="YES", DOAB_NO_WARM="1", DIAG_RIGID_PREFIX="/root/", DIAG_DUMP=os.environ.get("DIAG_DUMP", "__none__"))
isaac_py = str(Path.home() / "rss/isaac/bin/python")
for i in range(a.iters):
    gp = out / f"goal_it{i}.json"; json.dump(goal, open(gp, "w"), indent=1)
    od = out / f"it{i}"
    with open(out / f"it{i}.log", "w") as lg:
        subprocess.run(["timeout", "2400", isaac_py, a.diag, "--bundle", a.bundle, "--twin", a.twin, "--goal", str(gp),
                        "--out", str(od)], env=env, stdout=lg, stderr=subprocess.STDOUT)
    try:
        r = json.load(open(od / "level1_result.json")); rig = json.load(open(od / "diag_rigid.json"))
    except Exception as e:  # noqa: BLE001
        print(f"it{i}: no result ({e})", flush=True); break
    mv = r.get("bodies_moved_over_20mm_after_settle") or []
    worst = (r.get("worst_motion_after_settle") or [{}])[0]
    print(f"it{i}: pass={r.get('pass', r.get('checks_pass') and r.get('stable'))} checks={r.get('checks_pass')} "
          f"stable={r.get('stable')} moved>20mm={len(mv)} worst={worst} err={r.get('error')}", flush=True)
    pm = max([w["m"] for w in (r.get("worst_motion_after_settle") or []) if any(w["body"].startswith(p) for p in a.prefix)] or [0.0])
    print(f"it{i}: prefixed max motion {pm*1000:.1f} mm", flush=True)
    if a.stop_motion is not None and r.get("stable") and pm < a.stop_motion:
        shutil.copy(gp, out / "goal_final.json"); print("SETTLED(motion)", gp, flush=True); break
    if a.stop_motion is None and r.get("checks_pass") and r.get("stable"):
        shutil.copy(gp, out / "goal_final.json"); print("SETTLED", gp, flush=True); break
    n = 0
    for k in a.drop:
        goal["poses"].pop(k, None)
    for k in sorted(rig):
        if any(k.startswith(p) for p in a.prefix):
            goal["poses"][k] = [round(float(v), 6) for v in rig[k]]; n += 1
    if n == 0:
        print("no prefixed goal poses found in the dump", flush=True); break
    goal["_note"] = (goal.get("_note", "") + f" | fixer4c relax: rope poses <- settled it{i}").strip(" |")
