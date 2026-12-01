cd ~/rss/fixes/egoinfinity__GX011133_b4e4e51e327b
python3 - <<'PY'
from pathlib import Path
p = Path("staged/twin/scene.py"); s = p.read_text()
a = "xy_ranges=(-.0295,-.0285,.0295,.0285),z_range=(.0016,.030)))"; assert s.count(a) == 1
p.write_text(s.replace(a, "xy_ranges=(-.0295,-.0285,.0295,.0285),z_range=(-.0004,.030)))")); print("edited")
PY
rm -f staged/twin/twin_info.json; mkdir -p after_zm; export OMNI_KIT_ACCEPT_EULA=YES
~/rss/isaac/bin/python ~/rss/isaac_doab/measure_start.py --bundle staged/isaac --twin staged/twin --out after_zm/start > after_zm/start.log 2>&1
~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle staged/isaac --twin staged/twin --goal $PWD/l1_ref/doability/goal.json --out after_zm/level1 > after_zm/l1.log 2>&1
python3 ../fixv.py summary after_zm
