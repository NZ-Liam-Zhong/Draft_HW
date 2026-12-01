#!/bin/bash
# tri6 pack job: run in the job dir (bundle/ twin/ goal/goal_in.json cfg.json isaac_pack.py). bash packjob.sh <jobid> <nl1>
# isaac_pack (carried copy, md5 recorded) on bundle/ -> pack/goal.json, then LIVE level1 x nl1 on the packed goal. Uploads to jobpool/out/tri6/<jobid>/.
JOB=$1; NL=${2:-2}; O=gs://rss-frozen1000-sync/jobpool/out/tri6/$JOB
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y DOAB_NO_WARM=1 PXR_WORK_THREAD_LIMIT=1 DOAB_POSE_MAP_TIMEOUT_S=2400 DOAB_POSE_MAP_RETRY_TIMEOUT_S=2400
PY=$HOME/rss/isaac/bin/python; TK=$HOME/rss/isaac_doab; D=$(pwd)
rm -rf pack level1_* rc.txt
timeout 3600 $PY isaac_pack.py --bundle $D/bundle --twin $D/twin --goal $D/goal/goal_in.json --out $D/pack --doab $TK --cfg $D/cfg.json --no-l1 > pack.log 2>&1; echo "pack rc=$?" >> rc.txt
if [ -f pack/goal.json ]; then
  for k in $(seq 1 $NL); do timeout 2400 $PY $TK/level1.py --bundle $D/bundle --twin $D/twin --goal $D/pack/goal.json --out $D/level1_$k > l1_$k.log 2>&1; echo "l1_$k rc=$?" >> rc.txt; done
fi
md5sum $TK/*.py isaac_pack.py > toolkit_md5.txt; md5sum bundle/scene.usda twin/task.json twin/scene.py goal/* cfg.json pack/*.json pack/*.npy > input_md5.txt 2>/dev/null
grep -h ISAAC_PACK pack.log | tail -1 > summary.txt
python3 - $NL >> summary.txt 2>&1 <<'PY'
import json,sys
try:
    r=json.load(open('pack/pack_result.json')); print('gate', json.dumps(r.get('gate'))[:900]); print('layers', json.dumps(r.get('layers'))[:900]); print('items', json.dumps(r.get('items'))[:600])
except Exception as e: print('pack_result ERR', e)
for k in range(1,int(sys.argv[1])+1):
    try:
        r=json.load(open(f'level1_{k}/level1_result.json')); ch=r.get('checks',[])
        f=[(c['check'].get('measure'),str(c['check'].get('args',{}).get('a')),c.get('value')) for c in ch if not c.get('pass')]
        print(f"l1_{k} pass={r.get('pass')} stable={r.get('stable')} {len(ch)-len(f)}/{len(ch)} unmeas={r.get('unmeasurable')} breaks={str(r.get('joint_breaks'))[:200]} err={str(r.get('error'))[:100]} fail={f[:8]}")
    except Exception as e: print(f"l1_{k} ERR {e}")
PY
tail -c 20000 pack.log > pack_tail.log
tar czf out.tgz pack level1_* rc.txt toolkit_md5.txt input_md5.txt summary.txt pack_tail.log l1_*.log goal cfg.json 2>/dev/null
gsutil -q cp out.tgz $O/out.tgz
if [ -f pack/goal.json ]; then st=DONE; else st="DONE PACK_NOGOAL"; fi; [ -f pack/pack_result.json ] || st=FAILED
(echo "$st $JOB host=$(hostname)"; cat rc.txt summary.txt; grep -E 'level1.py|doab_eval.py|isaac_pack.py' toolkit_md5.txt) > RESULT.md
gsutil -q cp RESULT.md $O/RESULT.md
