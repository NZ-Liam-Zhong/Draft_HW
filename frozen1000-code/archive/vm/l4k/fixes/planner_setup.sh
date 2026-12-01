set -e
cd ~/rss
rm -rf isaac_doab_plan; cp -r isaac_doab isaac_doab_plan; rm -rf isaac_doab_plan/__pycache__ isaac_doab_plan/level2/__pycache__
cp fixes/_planner_in/l2/* isaac_doab_plan/level2/
for f in op_start.py rescore_loose.py; do [ -f $f.bak_fix1112 ] || cp -p $f $f.bak_fix1112; cp fixes/_planner_in/root/$f $f; done
python3 - <<'PY'
from pathlib import Path
p = Path.home() / "rss/plan_level2op.py"; s = p.read_text()
for sub in ("twin", "isaac"):
    a = f'f"to_gcp/doability/{{sid}}/{sub}"'
    assert s.count(a) == 1, a
    s = s.replace(a, f'(f"fixes_staged/{{sid[:-7]}}/as_doability/{sub}" if sid.endswith("__fixed") else f"to_gcp/doability/{{sid}}/{sub}")')
s = '"""FIX-VM COPY (2026-11-12): <sid>__fixed reads its twin/bundle from fixes_staged/<sid>/as_doability."""\n' + s
(Path.home() / "rss/plan_level2op_fixed.py").write_text(s); print("plan copy ok")
PY
for s in egoinfinity__8435c2a298a249e292291837267632d8 egoinfinity__GX011133_b4e4e51e327b egoinfinity__Video_ed2a305838d7; do
  d=robosimstudio/examples/live/twins/${s}__fixed__level1/doability; mkdir -p $d; cp fixes/$s/l1_ref/doability/goal.json $d/goal.json; done
echo setup ok
