import json, sys, os, fcntl
from pathlib import Path
H = Path(os.path.expanduser("~/rss/isaac_doab/regress"))
new = [
 {"id": "grain_pass_EM1-0649", "sid": "caryx__EM1-0649", "kind": "goal", "goal_file": "pass_in_pan.json", "requires": ["newton_grain"],
  "env": {"DOAB_NEWTON_GRAIN": "1"}, "covers": "newton_level1: 15% of the rice posed in the saucepan, Newton MPM settle keeps fill >= 0.10",
  "expect": {"pass": True, "pinned_pass": True, "checks": [{"i": 0, "measure": "fill_fraction", "args": {"a": "rice"}, "value": 0.141, "tol": 0.03, "pass": True, "measurable": True, "pinned": True}]}},
 {"id": "grain_fail_EM1-0649", "sid": "caryx__EM1-0649", "kind": "goal", "goal_file": "fail_on_table.json", "requires": ["newton_grain"],
  "env": {"DOAB_NEWTON_GRAIN": "1"}, "covers": "newton_level1: the same grains posed on the table outside the pan: fill 0, fail",
  "expect": {"pass": False, "pinned_pass": True, "checks": [{"i": 0, "measure": "fill_fraction", "args": {"a": "rice"}, "value": 0.0, "tol": 0.005, "pass": False, "measurable": True, "pinned": True}]}},
 {"id": "grain_flagoff_EM1-0649", "sid": "caryx__EM1-0649", "kind": "goal", "goal_file": "pass_in_pan.json", "requires": ["newton_grain"],
  "covers": "newton_level1 behind DOAB_NEWTON_GRAIN: flag off, grain_points ignored, Isaac reads the export (fill 0)",
  "expect": {"pass": False, "pinned_pass": True, "checks": [{"i": 0, "measure": "fill_fraction", "args": {"a": "rice"}, "value": 0.0, "tol": 0.005, "pass": False, "measurable": True, "pinned": True}]}},
 {"id": "grain_tmpl_EM1-0956", "sid": "caryx__EM1-0956", "kind": "goal", "goal_file": "rice_to_pan.json", "requires": ["newton_grain"],
  "env": {"DOAB_NEWTON_GRAIN": "1"}, "covers": "newton_level1 on a template RSS rice scene: 30% in the pan (>= 0.2), 70% left in the bin (<= 0.9)",
  "expect": {"pass": True, "pinned_pass": True, "checks": [
     {"i": 0, "measure": "fill_fraction", "args": {"a": "rice"}, "value": 0.30, "tol": 0.03, "pass": True, "measurable": True, "pinned": True},
     {"i": 1, "measure": "fill_fraction", "args": {"a": "rice"}, "value": 0.70, "tol": 0.03, "pass": True, "measurable": True, "pinned": True}]}},
]
with open(H / ".cases.json.lock", "w") as lk:
    fcntl.flock(lk, fcntl.LOCK_EX)
    cases = json.loads((H / "cases.json").read_text())
    ids = {c["id"] for c in new}
    cases = [c for c in cases if c["id"] not in ids] + new
    tmp = H / ".cases.json.grainl1.tmp"
    tmp.write_text(json.dumps(cases, indent=1, default=str))
    tmp.replace(H / "cases.json")
print("cases", len(cases))
