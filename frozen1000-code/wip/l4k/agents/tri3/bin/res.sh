#!/bin/bash
# res.sh <jobid>: fetch out.tgz into work/<sid>/res_<jobid>/ and summarize
J=$1; L=$(grep " $J " /home/test/rss/agents/tri3/work/jobs.log | tail -1); S=$(echo $L | awk '{print $2}')
D=/home/test/rss/agents/tri3/work/$S/res_$J; mkdir -p $D; cd $D
[ -f out.tgz ] || gsutil -q cp gs://rss-frozen1000-sync/jobpool/out/tri3/$J/out.tgz . || exit 1
tar xzf out.tgz
echo "== $S $J"; cat rc.txt | tr '\n' ' '; grep -E 'level1.py|doab_eval.py' toolkit_md5.txt | awk '{print substr($1,1,8)}' | tr '\n' ' '; echo
python3 - <<'P'
import json
try:
    d=json.load(open('level1/level1_result.json'))
except Exception as e:
    print('no level1 result', e); raise SystemExit
print('L1 pass',d.get('pass'),'checks_pass',d.get('checks_pass'),'stable',d.get('stable'),'def_ok',d.get('deformable_goal_ok'),'breaks',d.get('joint_breaks'),'moved',d.get('bodies_moved_over_20mm_after_settle'))
for c in d['checks']:
    ck=c.get('check'); ck=ck if isinstance(ck,dict) else {}
    print('  ',c.get('pass'),str(c.get('value'))[:12],ck.get('measure'),json.dumps(ck.get('args'))[:110], str(c.get('unmeasurable') or '')[:100])
try:
    s=json.load(open('start/measure_start.json'))
    print('start stable',s.get('stable'),'agree',[c.get('agrees_with_holds_at_start') for c in s.get('checks',[])], 'vals',[str(c.get('value'))[:8] for c in s.get('checks',[])])
except Exception as e: print('no start',e)
P
