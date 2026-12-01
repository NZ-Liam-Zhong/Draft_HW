#!/bin/bash
# tri6 L1 re-verify job: bash l1job.sh <jobid> <nl1> ; run inside the job dir (contains bundle/, [twin/], [task/info in bundle/doab], goal/goal.json)
# Uses the LIVE toolkit ~/rss/isaac_doab (md5s recorded, never refused). Uploads out.tgz + RESULT.md to jobpool/out/tri6/<jobid>/.
JOB=$1; NL=${2:-2}; O=gs://rss-frozen1000-sync/jobpool/out/tri6/$JOB
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y DOAB_POSE_MAP_TIMEOUT_S=2400 DOAB_POSE_MAP_RETRY_TIMEOUT_S=2400
PY=$HOME/rss/isaac/bin/python; TK=$HOME/rss/isaac_doab
if [ -d twin ]; then A="--twin twin"; else A="--task bundle/doab/task_rss.json --info bundle/doab/doab_info.json"; fi
rm -rf level1_* start rc.txt
for k in $(seq 1 $NL); do timeout 3000 $PY $TK/level1.py --bundle bundle $A --goal goal/goal.json --out level1_$k > l1_$k.log 2>&1; echo "l1_$k rc=$?" >> rc.txt; done
timeout 900 $PY $TK/measure_start.py --bundle bundle $A --out start > start.log 2>&1; echo "start rc=$?" >> rc.txt
md5sum $TK/*.py > toolkit_md5.txt; (md5sum bundle/scene.usda goal/* ; [ -d twin ] && md5sum twin/task.json twin/scene.py; [ -d twin ] || md5sum bundle/doab/*) > input_md5.txt 2>/dev/null
for k in $(seq 1 $NL); do tail -c 20000 l1_$k.log > l1_${k}_tail.log; done
tar czf out.tgz level1_* start rc.txt toolkit_md5.txt input_md5.txt l1_*_tail.log start.log 2>/dev/null
gsutil -q cp out.tgz $O/out.tgz
python3 - $NL > summary.txt 2>&1 <<'PY'
import json,sys
for k in range(1,int(sys.argv[1])+1):
    try:
        r=json.load(open(f'level1_{k}/level1_result.json')); ch=r.get('checks',[])
        f=[(c['check'].get('measure'),str(c['check'].get('args',{}).get('a'))[-40:],c.get('value')) for c in ch if not c.get('pass')]
        print(f"l1_{k} pass={r.get('pass')} stable={r.get('stable')} {len(ch)-len(f)}/{len(ch)} unmeas={r.get('unmeasurable')} err={str(r.get('error'))[:100]} fail={f[:8]}")
    except Exception as e: print(f"l1_{k} ERR {e}")
PY
if [ -f level1_1/level1_result.json ]; then st=DONE; else st=FAILED; fi
(echo "$st $JOB host=$(hostname)"; cat rc.txt summary.txt; grep -E 'level1.py|doab_eval.py|measure_start.py' toolkit_md5.txt) > RESULT.md
gsutil -q cp RESULT.md $O/RESULT.md
