"""settle_goal.py PKG GOAL_IN OUT_DIR TAG [SECONDS=6] : fixer2m (ruling 2, relax.py precedent fx4c): run level1_diag (official
level1.py ab0530a5 + final rigid pose dump) on GOAL_IN for SECONDS, then write OUT_DIR/goal_<TAG>_settled.json = GOAL_IN with
every task part pose replaced by its settled world pose (position + orientation). Other goal entries unchanged."""
import json, os, subprocess, sys
from pathlib import Path
D = Path(sys.argv[1]); S = D / "staged"; G = json.load(open(sys.argv[2])); out = Path(sys.argv[3]); tag = sys.argv[4]
sec = sys.argv[5] if len(sys.argv) > 5 else "6"
t = json.loads((S / "task_definition.json").read_text())
B = {v["body_paths"][0]: k for k, v in t["native_object_bindings"].items() if v and v.get("dynamic") and v.get("body_paths")}
od = out / f"diag_{tag}"; env = dict(os.environ, OMNI_KIT_ACCEPT_EULA="YES", DIAG_RIGID_PREFIX="/World/", DIAG_DUMP="__none__")
with open(out / f"diag_{tag}.log", "w") as lg:
    subprocess.run(["nice", "-n", "5", "timeout", "2400", str(Path.home() / "rss/isaac/bin/python"), str(Path.home() / "rss/fixes2/f2k/level1_diag.py"),
                    "--bundle", str(S), "--task", str(S / "doab/task_rss.json"), "--info", str(S / "doab/doab_info.json"),
                    "--goal", sys.argv[2], "--out", str(od), "--seconds", sec], env=env, stdout=lg, stderr=subprocess.STDOUT)
rig = json.load(open(od / "diag_rigid.json")); r = json.load(open(od / "level1_result.json"))
n = 0
for b, nm in B.items():
    if b in rig and nm in G["poses"]: G["poses"][nm] = [round(float(v), 6) for v in rig[b]]; n += 1
G["_note"] = (G.get("_note", "") + f" | fixer2m settle: {n} part poses <- level1_diag {sec}s settle ({tag})").strip(" |")
json.dump(G, open(out / f"goal_{tag}_settled.json", "w"), indent=1)
print(tag, "replaced", n, "stable", r.get("stable"), "pass", r.get("pass"), "worst", (r.get("worst_motion_after_settle") or [None])[0])
