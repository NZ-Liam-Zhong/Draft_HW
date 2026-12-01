"""cover.py STAGED [--write] : native_coverage_fixer2 for an E package from task_definition.json success_conditions (fixer2c).
Each native scene predicate -> the checks carrying that predicate+args; each retained source final clause -> actor clause
(robot/gripper/hand) or the checks on the objects it names. Prints UNCOVERED items; writes only with --write and none uncovered."""
import json, sys, re
from pathlib import Path
S = Path(sys.argv[1]); t = json.loads((S / "doab/task_rss.json").read_text()); td = json.loads((S / "task_definition.json").read_text())
sc = td.get("success_conditions") or {}; checks = t["success"]["checks"]
def desc(c): return f'{c["measure"]}{"(hold %ss)" % c["hold_s"] if c.get("hold_s") else ""}'
cov, unc = {}, []
for p in sc.get("all_scene_predicates") or []:
    k = f'{p["predicate"]}({",".join(p["args"])})'
    m = [desc(c) for c in checks if (c.get("predicate") or "").lower() == p["predicate"].lower() and list(c.get("pred_args") or []) == list(p["args"])]
    if m: cov[k] = f"{len(m)} check(s): " + ", ".join(m)
    else: cov[k] = ""; unc.append(k)
names = {a for c in checks for a in (c.get("pred_args") or [])}
for r in sc.get("additional_requirements") or []:
    if r.get("requirement") != "retained_source_final_clause": continue
    txt = r["text"]; k = "clause: " + txt
    if re.search(r"\b(robot|gripper|hand|hands|finger|fingers|grasp\w*)\b", txt, re.I):
        cov[k] = "excluded_actor_clause: robot/gripper contact or grasp state depends on the future embodiment; not scene geometry (Level 2 release)"
        continue
    hit = [n for n in names if re.search(r"\b" + re.escape(n) + r"\b", txt)]
    hc = [desc(c) + "(" + ",".join(c.get("pred_args") or []) + ")" for c in checks if set(c.get("pred_args") or []) & set(hit)]
    held = [c for c in checks if c["measure"] == "containment" and c.get("op") == ">=" and c.get("hold_s")]
    if not hit and re.search(r"stabl|remain", txt, re.I) and held:
        cov[k] = f"restates the containment predicates with stability: checked by all {len(held)} containment checks held >= {min(c['hold_s'] for c in held)} s"; continue
    if hit and hc: cov[k] = "restates native predicates; checked by " + "; ".join(sorted(set(hc)))
    else: cov[k] = ""; unc.append(k)
print(json.dumps(cov, indent=1)[:3000]); print("UNCOVERED", unc)
if "--write" in sys.argv and not unc:
    t["native_coverage_fixer2"] = cov; (S / "doab/task_rss.json").write_text(json.dumps(t, indent=1)); print("written")
