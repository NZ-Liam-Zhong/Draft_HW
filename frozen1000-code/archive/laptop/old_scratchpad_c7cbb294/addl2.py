"""addl2.py STAGED REGEX REASON : add retained clauses matching REGEX to parse_corrections_fixer2.level2_clauses (fixer2f)"""
import json, sys, re, shutil, os
S, rx, reason = sys.argv[1:4]; tp = S + "/doab/task_rss.json"
if not os.path.exists(tp + ".pre_f2f_l2"): shutil.copy(tp, tp + ".pre_f2f_l2")
t = json.load(open(tp)); td = json.load(open(S + "/task_definition.json"))
pc = t.setdefault("parse_corrections_fixer2", {}); l = pc.setdefault("level2_clauses", [])
for r in (td.get("success_conditions") or {}).get("additional_requirements") or []:
    if r.get("requirement") == "retained_source_final_clause" and re.search(rx, r["text"]) and not any(x["text"] == r["text"] for x in l):
        l.append({"text": r["text"], "reason": reason}); print("L2:", r["text"])
json.dump(t, open(tp, "w"), indent=1)
