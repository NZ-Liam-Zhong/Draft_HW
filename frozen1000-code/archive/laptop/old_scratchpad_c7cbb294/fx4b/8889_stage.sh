# fixer4b: stage raw_88898040 (goal-only fix) to fixes_staged/, with the goal folder (json + npy + build scripts)
set -e; cd ~/rss/fixes; S=egoinfinity__raw_88898040dccf; B=gs://rss-frozen1000-sync/fixes_staged/$S
rm -rf $S/after $S/l1_ref; mkdir -p $S/after $S/l1_ref
cp -r $S/fx4b/v3 $S/after/level1; cp -r $S/fx4b/start2 $S/after/start; cp $S/fx4b/g2/goal2.json $S/l1_ref/goal.json
cp $S/fx4/build_goal.py $S/fx4b/g2/build_goal_fx4.py; cp $S/fx4b/build_goal2.py $S/fx4b/g2/
python3 - <<'PY'
import json
p="egoinfinity__raw_88898040dccf/FIX.md"; s=open(p).read()
for v in ("v1","v2","v3"):
    r=json.load(open(f"egoinfinity__raw_88898040dccf/fx4b/{v}/level1_result.json"))
    s+=f"\n- {v}: pass={r['pass']} stable={r['stable']} {sum(c['pass'] for c in r['checks'])}/12 pose_map={'ok' if not r.get('pose_map_error') else r['pose_map_error'][:40]+'... (no fallback)'}"
open(p,"w").write(s+"\n- VERIFY uses v3 (L1) and start2 (start); goal + shapes published under goal_fx4b/.\n")
PY
bash r4_stage.sh $S $S "fixer4b goal-only: settled carton contents + ties re-laid flat on their cards (a1 sleeve shapes, no stretch)" accept
gcloud storage rsync -r -q $S/fx4b/g2 $B/goal_fx4b
gcloud storage ls $B/ ; gcloud storage cat $B/VERIFY.json | python3 -c "import json,sys;v=json.load(sys.stdin);print(v['verdict'],v['level1']['checks'],v['start_after'])"
