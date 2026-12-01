#!/bin/bash
# fixer1ak 91ab variant: shipped caps (RSS_SOFT_UNCAP=off) (copy of fixer1ah f1ah_exp.sh): trial film-pipe export (read-only use of ~/rss/film_reexport/pipe, flat rest bend as the film agent ran
# these twins) + production isaac_check, for iterating a twin layout before asking the film agent to re-export.
# f1ah_exp.sh SID LABEL TWINDIR [settle=100]  -> SID/f1ak/LABEL/{isaac,export.log,check.log}
cd ~/rss/fixes1x; S=$1; L=$2; TW=$(readlink -f $3); ST=${4:-100}; D=$PWD/$S/f1ak/$L; rm -rf $D; mkdir -p $D
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 RSS_FR_REST_BEND=flat RSS_SOFT_UNCAP=off
R=~/rss/film_reexport; PP=$R/pipe
(cd ~/rss/robosimstudio && PYTHONPATH=$PP:$R/tools/hooks:$HOME/rss/robosimstudio /usr/bin/time -f "EXPORT_WALL %e" timeout 3000 .venv/bin/python -m rss_isaac_export $TW --out $D/isaac --settle $ST > $D/export.log 2>&1)
timeout 1200 ~/rss/isaac/bin/python $PP/rss_isaac_export/isaac_check.py $D/isaac --gpu 0 > $D/check.log 2>&1
python3 - $D <<"P"
import json,sys
d=json.load(open(sys.argv[1]+"/isaac/isaac_check.json"))
print("REST",sys.argv[1].split("/")[-1],"ok",d["ok"],"strict",d["strict_ok"],"rigid_over",d["n_bodies_over_rest_tol"],"maxdrift_mm",round(1000*(d["max_rest_drift_m"] or 0),1),"worst",d.get("worst_drift"))
for x in d["deformables"]:
    if (x.get("peak_point_motion_m") or 0)>.02 or (x.get("lowest_point_drop_m") or 0)>.02: print("  ",x["prim"],"peak",x["peak_point_motion_m"],"drop",x["lowest_point_drop_m"])
P
echo EXP_DONE $S $L
D=$PWD/$S/f1ak/$L
timeout 900 ~/rss/isaac/bin/python ~/rss/film_reexport/tools/bag_test.py --bundle $D/isaac --twin $TW --pairs capsule_base_1:zip_bag_1 --mode drop --out $D/bag_drop.json > $D/bag.log 2>&1
grep BAGTEST $D/bag.log
