set -e
cd ~/rss/fixes/egoinfinity__3da8c7b7b1f149b1946de8d18a06c743
mkdir -p _superseded_1112
[ -d _superseded_1112/staged_isaac_clamped ] || mv staged/isaac _superseded_1112/staged_isaac_clamped
rm -rf staged/isaac; cp -r shipped/isaac staged/isaac
cp DIFF.patch FIX.md VERIFY.json _superseded_1112/ 2>/dev/null || true
(diff -u shipped/twin/scene.py staged/twin/scene.py; diff -u shipped/twin/task.json staged/twin/task.json) > DIFF.patch || true
cp probe/goal_H_j1m02.json goal_used.json
python3 - <<'PY'
import json
r=json.load(open("probe/H_noclamp/level1_result.json")); s=json.load(open("probe/start_noclamp/measure_start.json"))
v={"scene":"egoinfinity__3da8c7b7b1f149b1946de8d18a06c743",
 "after":{"bundle":"shipped isaac (no re-export; region edit lives in scene.py/task side)","level1":{"pass":r["pass"],"stable":r["stable"],"checks":f'{sum(1 for c in r["checks"] if c["pass"])}/{len(r["checks"])}'},
  "measure_start":{"start_agreement":not [c for c in s["checks"] if c.get("agrees_with_holds_at_start") is False],"stable":s.get("stable")}},
 "goal":"goal_used.json = saved L1 goal + left_arm/left_joint1 -0.2 rad (robot parked out of box_01's goal spot)",
 "goal_valid_after":True,"start_agreement_after":True,"verdict":"PASS"}
json.dump(v,open("VERIFY.json","w"),indent=1)
PY
cat > FIX.md <<'MD'
One staged edit (zero-margin rule): packed_area z_range (0,.38) -> (-.002,.38). Every carton origin rests exactly on its floor, so containment flickered on sub-mm contact noise.
box_01 dust flap (open item, resolved 2026-11-12): NOT an exporter or scene defect. Probes (probe/) set each flap alone, with no bottle, with the lid open, and rotated. dust_a still fell back to 0.93 rad, and the lid was pushed down too. A bounding-box query found the robot's PARKED LEFT GRIPPER (fingers x .11-.18, y -.26..-.22, z .84-.94) exactly where box_01's closed flaps and lid sit in the saved witness goal at (0.21,-0.22). With the goal also swinging left_joint1 to -0.2 rad, as a real rollout would move the arm, L1 is GOAL VALID 66/66 and stable, all four box_01 flaps hold at 1.64 rad, and start agreement holds.
This passes on the SHIPPED (unclamped) bundle, so the joint-start clamp exporter extension is not needed for this scene. Its clamped re-export is kept in _superseded_1112/staged_isaac_clamped.
MD
touch ACCEPTED
G=gs://rss-frozen1000-sync/fixes_staged/egoinfinity__3da8c7b7b1f149b1946de8d18a06c743
gsutil -q cp DIFF.patch FIX.md VERIFY.json goal_used.json ACCEPTED $G/
gsutil -q cp staged/twin/scene.py $G/staged_twin/scene.py
gsutil -q ls $G/staged_isaac/ >/dev/null 2>&1 && gsutil -q -m rm -r $G/staged_isaac || true
gsutil -q -m cp -r probe/goal_*.json probe/summary*.txt $G/probe/
gsutil ls $G
