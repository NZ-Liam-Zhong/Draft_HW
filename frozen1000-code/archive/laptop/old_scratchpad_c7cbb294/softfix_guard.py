"""Can a soft-motion adjustment (NAS <scene>/adjust_attempt/) be delivered without hand review?
User-approved 2026-11-06: auto-deliver when it passes Isaac (strict or relaxed) under the soft-motion rule, and hold it for review if
it removed objects or reduced stiffness beyond the bounds in fix_rules.py (user, 2026-11-06). Prints DELIVER, HOLD <why>, or SKIP <why> (not a soft-motion attempt / not
passing). Exit 0 only for DELIVER."""
import json, re, sys
from pathlib import Path

d = Path(sys.argv[1])
F = d / "adjust_attempt"


def J(p):
    try:
        return json.load(open(p))
    except Exception:
        return None


st = J(F / "result" / "status.json") or {}
new = J(F / "result" / "isaac" / "isaac_check.json") or {}
old = J(d / "isaac" / "isaac_check.json") or {}
v = st.get("verdict") or {}
if "deform_motion_tol_m" not in new:
    print("SKIP not checked under the soft-motion rule"); sys.exit(2)
if not (new.get("ok") and v.get("class") == "pass"):
    print("SKIP does not pass"); sys.exit(2)
if not (st.get("changed_lines") or 0):
    print("SKIP no change"); sys.exit(2)
if new.get("tolerance") not in ("strict", "relaxed"):   # relaxed accepted too (user, 2026-11-06), as elsewhere
    print(f"HOLD tolerance {new.get('tolerance')}"); sys.exit(1)

why = []
nb, ob = new.get("rigid_bodies_in_stage") or 0, old.get("rigid_bodies_in_stage") or 0
nd, od = len(new.get("deformables") or []), len(old.get("deformables") or [])
# removals / softening: the user-approved bounds (2026-11-06) in fix_rules.py replace the old "never" rule
import subprocess
fr = subprocess.run([sys.executable, "-I", str(Path(__file__).with_name("fix_rules.py")), str(d / "twin" / "scene.py"),
                     str(F / "twin" / "scene.py"), str(F / "twin" / "task.json"), str(F / "twin" / "REPORT.md"),
                     str(ob), str(nb if old else ob), str(od), str(nd if old else od)], capture_output=True, text=True)
try:
    r = json.loads(fr.stdout)
except Exception:
    r = {"verdict": "HOLD", "why": ["fix_rules failed: " + (fr.stderr or fr.stdout)[-200:]], "changes": []}
why += r["why"]
if r.get("changes"):
    (F / "FIX_CHANGES.txt").write_text("\n".join(r["changes"]) + "\n")

if why:
    print("HOLD " + "; ".join(why)); sys.exit(1)
print("DELIVER"); sys.exit(0)
