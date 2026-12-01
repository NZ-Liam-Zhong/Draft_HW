#!/bin/bash
# TEST ONLY: L1 on a copy of the exported bundle with every OmniPhysicsElementCollisionFilter's filterEnabled = True
# (what level1 would do if it switched the filter with the attachment). Usage: l1_filteron.sh SID GOAL_JSON OUTDIR
S=$1; G=$2; O=$3; R=~/rss/film_reexport_x; B=$R/out/$S/isaac; C=$O/bundle_filteron
rm -rf $O; mkdir -p $O; cp -r $B $C
~/rss/robosimstudio/.venv/bin/python - $C/scene.usda > $O/flip.log 2>&1 <<'PY'
import sys
from pxr import Usd
st = Usd.Stage.Open(sys.argv[1]); n = 0
for p in st.Traverse():
    if p.GetTypeName() == "OmniPhysicsElementCollisionFilter":
        p.GetAttribute("omniphysics:filterEnabled").Set(True); n += 1; print("on", p.GetPath())
st.GetRootLayer().Save(); print("filters on", n)
PY
md5sum $B/scene.usda $C/scene.usda >> $O/flip.log
OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 DOAB_POSE_MAP_TIMEOUT_S=600 timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $C --twin $R/src/$S/twin --goal $G --out $O/l1 > $O/l1.log 2>&1
echo "rc=$?" >> $O/flip.log
