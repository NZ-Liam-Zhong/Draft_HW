#!/bin/bash
# run.sh <scene_dir_on_C> <label> <cap_m> <pad_m> : export the twin with the capped soft offsets and run the Isaac check
TW=$1; L=$2; W=/home/rss/dev/offtest/out/$(basename $(dirname $TW))_$L; rm -rf $W; mkdir -p $W
export OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4 TMPDIR=/home/rss/tmp CUDA_VISIBLE_DEVICES=1
export PYTHONPATH=/home/rss/dev/offtest RSS_SOFT_REST_CAP_M=$3 RSS_SOFT_CONTACT_PAD_M=$4; unset ROBOSIMSTUDIO_DEVICE; cd /home/rss/tmp
timeout 1500 /opt/rss/r2/robosimstudio/.venv/bin/python -m rss_isaac_export "$TW" --out $W/isaac --settle 100 --cloth-render subdiv --cloth-render-levels 1 > $W/log.txt 2>&1
timeout 900 /root/autodl-tmp/isaac/bin/python /home/rss/dev/offtest/rss_isaac_export/isaac_check.py $W/isaac --gpu 0 >> $W/log.txt 2>&1
python3 - $W <<'P'
import json,sys
W=sys.argv[1]
try: c=json.load(open(W+"/isaac/isaac_check.json"))
except Exception: print(W, "NO RESULT"); sys.exit()
bad=[d for d in c.get("deformables") or [] if (d.get("lowest_point_drop_m") or 0)>0.02 or (d.get("max_point_motion_m") or 0)>0.05 or not d.get("finite")]
worst=max([d.get("max_point_motion_m") or 0 for d in c.get("deformables") or []]+[0])
print(W.split("/")[-1], "PASS" if c.get("ok") else "FAIL", "| soft moving:", len(bad), "of", len(c.get("deformables") or []), "| worst motion %.0f mm" % (1000*worst), "| rigid rest fails", len(c.get("rest_failures") or []))
P
