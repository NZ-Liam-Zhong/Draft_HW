set -e
cd ~/rss/fixes/egoinfinity__raw_81aae0002258
python3 -c "
import json; r=json.load(open('after/start/measure_start.json'))
for c in r['checks']:
  if c['check']['measure']=='upright': print('upright start', c.get('t0'), c.get('detail'), c.get('agrees_with_holds_at_start'))
"
python3 ../fixv.py report egoinfinity__raw_81aae0002258 > /dev/null
python3 - <<'PY'
import json
v=json.load(open("VERIFY.json"))
v["verdict"]="PASS_START (upright restored; Isaac check ok; start agrees for all checks incl. upright; L1 cannot certify: closed pouch posed rigidly; needs Level 2)"
v["level1_note"]="Level 1 not certifiable for this scene (charms cannot be placed inside a rigidly posed closed pouch)"
json.dump(v,open("VERIFY.json","w"),indent=1)
PY
cat > FIX.md <<'MD'
REVISED 2026-11-12 (fixing agent 2, coordinator decision): one staged edit, in scene.py: rss.seal(..., release_pos_tol=.02). In Isaac the empty film settles in the first 0.1 s and swings the lip strips 6-11 mm off the mated pose. That armed the default 6 mm re-arm, and the seal closed itself at 0.15 s with no contact. The bundle was re-exported: the seal now stays open (0 events over 2 s, seal_test/), the gates pass, and roundtrip is null as shipped. Side effect: re-closing needs the lips opened 20 mm first (sealing is not scored).
upright(packing_pouch) >= 0.75 is RESTORED. The earlier staged removal is superseded (_superseded_1112/). doab_eval 2b780852+ measures a bag's upright along its sewn-bottom -> mouth axis, as the task notes define it. task.json differs from shipped only by a note.
Re-verified: Isaac check ok, and start agreement holds for every check (upright reads below 0.75 at start, holds_at_start false). Level 1 cannot certify, because it poses the closed pouch rigidly, so charms cannot be placed inside. Goal validity needs Level 2. The hold-grip L2 run (on the version without upright) was NOT SHOWN: void, palm proximity during the park, wall budget. Separately, it found that containment in a deformable container uses the world AABB (chain false positives), an evaluator gap.
NOT ACCEPTED: awaits Level 2.
MD
G=gs://rss-frozen1000-sync/fixes_staged/egoinfinity__raw_81aae0002258
gsutil -q cp DIFF.patch FIX.md VERIFY.json $G/
gsutil -q cp staged/twin/task.json $G/staged_twin/task.json
gsutil -q cp -r _superseded_1112 $G/
gsutil -q ls $G/as_doability/twin/task.json && gsutil -q cp staged/twin/task.json $G/as_doability/twin/task.json || true
echo published
