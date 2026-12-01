#!/bin/bash
# fixer1al: trial film-pipe export (read-only use of ~/rss/film_reexport/pipe, RSS_FR_REST_BEND=flat as the ACCEPTED export) + production
# isaac_check. f1al_exp.sh SID LABEL TWINDIR [settle=100] -> SID/f1al/LABEL/{isaac,export.log,check.log}  (copy of fixer1ah f1ah_exp.sh)
cd ~/rss/fixes1g; S=$1; L=$2; TW=$(readlink -f $3); ST=${4:-100}; D=$PWD/$S/f1al/$L; rm -rf $D; mkdir -p $D
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 RSS_FR_REST_BEND=flat
R=~/rss/film_reexport; PP=$R/pipe
(cd ~/rss/robosimstudio && PYTHONPATH=$PP:$R/tools/hooks:$HOME/rss/robosimstudio /usr/bin/time -f "EXPORT_WALL %e" timeout 3000 .venv/bin/python -m rss_isaac_export $TW --out $D/isaac --settle $ST > $D/export.log 2>&1)
timeout 1200 ~/rss/isaac/bin/python $PP/rss_isaac_export/isaac_check.py $D/isaac --gpu 0 > $D/check.log 2>&1
python3 - $D <<"P"
import json,sys
d=json.load(open(sys.argv[1]+"/isaac/isaac_check.json"))
print("REST",sys.argv[1].split("/")[-1],"ok",d["ok"],"strict",d["strict_ok"],"rigid_over",d["n_bodies_over_rest_tol"],"maxdrift_mm",round(1000*(d["max_rest_drift_m"] or 0),1),"worst",d.get("worst_drift"))
for x in d["deformables"]:
    print("  ",x["prim"],"peak",x.get("peak_point_motion_m"),"drop",x.get("lowest_point_drop_m"))
P
echo EXP_DONE $S $L
