#!/usr/bin/env python3
"""stage.py <cfg.json> <sid>: build /tmp/tri1/stage/<dir>/ in fixes_staged format."""
import json, sys, os, shutil, hashlib, glob, datetime, re
C = json.load(open(sys.argv[1]))[sys.argv[2]]
sid = sys.argv[2]; D = f"/tmp/tri1/stage/{C['dir']}"
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
if os.path.exists(D): shutil.rmtree(D)
os.makedirs(D)
ign = shutil.ignore_patterns("__pycache__", "run", "*.pyc")
shutil.copytree(C["bundle"], f"{D}/staged_isaac", ignore=ign)
shutil.copytree(C["twin"], f"{D}/staged_twin", ignore=ign)
gdir = os.path.dirname(C["goal"]); g = json.load(open(C["goal"]))
shutil.copy(C["goal"], f"{D}/goal_used.json")
for n in re.findall(r'[\w.-]+\.npy', json.dumps(g)):
    shutil.copy(f"{gdir}/{n}", f"{D}/{n}")
for extra in C.get("extra", []):
    os.makedirs(os.path.dirname(f"{D}/{extra[1]}"), exist_ok=True); shutil.copy(extra[0], f"{D}/{extra[1]}")
if C.get("diff"): shutil.copy(C["diff"], f"{D}/DIFF.patch")
runs = {}
for i, r in enumerate(C["l1_runs"]):
    o = f"{D}/results/level1" + ("" if i == 0 else f"_{i+1}")
    os.makedirs(o)
    for f in ("level1_result.json", "evidence.json", "run.log"):
        if os.path.exists(f"{r}/{f}"): shutil.copy(f"{r}/{f}", f"{o}/{f}")
    res = json.load(open(f"{r}/level1_result.json"))
    fails = [c for c in res["checks"] if not c.get("pass")]
    runs[os.path.relpath(o, D)] = {"pass": res.get("pass"), "stable": res.get("stable"), "error": res.get("error"),
        "checks": f"{len(res['checks'])-len(fails)}/{len(res['checks'])}", "failing": fails,
        "deformable_goal_ok": res.get("deformable_goal_ok"),
        "passing": [f"{c['check'].get('measure')}({c['check'].get('args',{}).get('a')},{c['check'].get('args',{}).get('b')}) -> {c.get('value')}" for c in res["checks"] if c.get("pass")]}
tk = os.path.expanduser(C.get("toolkit", "~/rss/isaac_doab"))
now = datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ")
V = {"scene": sid, "frozen_id": sid, "agent": "tri1", "date": now, "kind": C["kind"],
 "base_twin_src": f"gs://rss-frozen1000-sync/to_gcp/doability/{sid}/twin",
 "base_twin_scene_sha256": C["base_sha"],
 "staged_twin_scene_sha256": sha(f"{D}/staged_twin/scene.py"),
 "staged_task_sha256": sha(f"{D}/staged_twin/task.json"),
 "twin_src": C["twin_src"], "twin_changed": C["twin_changed"],
 "scene_bundle_src": C["bundle_src"], "bundle_changed": C["bundle_changed"],
 "scene_usda_md5": md5(f"{D}/staged_isaac/scene.usda"),
 "goal_src": C["goal_src"], "goal_md5": md5(C["goal"]),
 "evaluator": {"level1_md5": md5(f"{tk}/level1.py")[:8], "doab_eval_md5": md5(f"{tk}/doab_eval.py")[:8], "toolkit": C.get("toolkit_note", "deployed ~/rss/isaac_doab on rss-fix-l4h")},
 "L1_after": runs, "how": "standalone level1.py --bundle staged_isaac --twin staged_twin --goal goal_used.json (same files as staged here)",
 "level1": {"verdict_line": "GOAL VALID" if all(v["pass"] for v in runs.values()) else "NOT VALID"},
 "verdict": "PASS" if all(v["pass"] and v["stable"] for v in runs.values()) else "FAIL"}
V.update(C.get("verify_extra", {}))
json.dump(V, open(f"{D}/VERIFY.json", "w"), indent=1)
open(f"{D}/FIX.md", "w").write(f"# {sid} (tri1, {now})\n\n{C['fix_md']}\n")
if V["verdict"] == "PASS":
    open(f"{D}/ACCEPTED", "w").write(f"ACCEPTED {now} tri1: {C['accepted']}\n")
print(sid, C["dir"], V["verdict"], {k: v["checks"] for k, v in runs.items()}, V["evaluator"])
