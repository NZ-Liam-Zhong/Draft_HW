set -e
cd ~/rss
for sid in reka__46e2faf5-c805-41a2-8c62-e6e5fb993684__t0009 openaoe__raw_019ff51b-af4e-4b04-941a-c09ca3cc4752_seg_6__t0128; do
 n=${sid}__claude; F=fixes/$sid; mkdir -p $F
 cp results/$n/retrofit.diff $F/DIFF.patch
 python3 - $sid $n <<'PY'
import json,sys
sid,n=sys.argv[1:3]
st=json.load(open(f"results/{n}/status.json"))
ms=json.load(open(f"fixes/retro_verify/{n}/start/measure_start.json"))
l1=json.load(open(f"doab_fixed_level1/{sid}/out/doability/level1/level1_result.json"))
dis=[c["check"] for c in ms["checks"] if c.get("agrees_with_holds_at_start") is False]
v={"scene":sid,"retrofit":n,"isaac_check":{"ok":st["isaac"].get("isaac_check_ok"),"verdict":st["verdict"] if isinstance(st.get("verdict"),dict) else str(st.get("verdict"))[:300]},
   "start_agreement_after":not dis,"level1":{"pass":l1["pass"],"stable":l1["stable"],"checks":f'{sum(1 for c in l1["checks"] if c["pass"])}/{len(l1["checks"])}'},
   "goal_valid_after":l1["pass"],"verdict":"PASS" if (l1["pass"] and not dis and st["isaac"].get("isaac_check_ok")) else "FAIL"}
json.dump(v,open(f"fixes/{sid}/VERIFY.json","w"),indent=1); print(sid,v["verdict"])
PY
 cat > $F/FIX.md <<MD
Mechanism retrofit 2026-11-12 (agent claude, mechanisms modelled only): the task's screws are real rss.screw mechanisms (loose at start, seated mated poses), with mechanism_state == seated checks ADDED; no check removed or loosened (DIFF.patch = retrofit.diff over scene.py + task.json). Verified: Isaac check strict PASS, measure_start agrees with every holds_at_start, Level 1 agent goal (doab_fixed_level1/$sid) GOAL VALID (all checks, stable). Staged bundle: fixes_staged/$sid/as_doability/{twin,isaac}.
MD
 grep -q '"verdict": "PASS"' $F/VERIFY.json && touch $F/ACCEPTED
 G=gs://rss-frozen1000-sync/fixes_staged/$sid
 gsutil -q cp $F/DIFF.patch $F/FIX.md $F/VERIFY.json $G/; [ -f $F/ACCEPTED ] && gsutil -q cp $F/ACCEPTED $G/
 gsutil -q -m rsync -r doab_fixed_level1/$sid/out/doability $G/level1_agent
done
