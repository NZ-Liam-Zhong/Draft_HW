#!/bin/bash
# pkg6_goal_lane.sh: paired-goal pkg6 scenes (coordinator 05:34Z option a): test twin + goal owner's goal_used.json as L1 -> verify_test; ACC -> publish_twinedit (PUB_FSD = goal staging)
cd ~/rss/film_reexport; B=gs://rss-frozen1000-sync/film_reexport; FS=gs://rss-frozen1000-sync/fixes_staged
run() { S=$1; FSD=$2; NOTE=$3
  echo "$(date -u +%TZ) start $S (goal $FSD)"; gsutil -q -m rm -r $B/verify_test/$S/ 2>/dev/null
  [ -d src/$S ] && mv src/$S src_prev_pkg6g_$S.local
  FR_FS_DIR=$FSD FR_L1_GOAL=$FS/$FSD/goal_used.json FR_TWIN_URL=$B/test_twins/$S/twin bash tools/fr_scene_test.sh $S 4 > logs/pkg6_$S.out 2>&1
  if gsutil -q stat $B/verify_test/$S/ACCEPTED; then PUB_FSD=$FSD bash tools/publish_twinedit.sh $S "$NOTE"
  else echo "$(date -u +%TZ) $S NOT ACCEPTED (verify_test/$S, logs/pkg6_$S.out)"; fi; }
run egoinfinity__c03acad4ef67418c87288feba57915d3 egoinfinity__c03acad4ef67418c87288feba57915d3__tri3 "seal break_force per point from scratch/f7c/seals/seals.json 9a22e938 (zip inner 6.178 N/15mm, BB/T 0014-2011); L1 = __tri3 goal (byte-identical to live released goal)"
run egoinfinity__8c34603b0a7b428e915b277e776fe2e4 egoinfinity__8c34603b0a7b428e915b277e776fe2e4 "tray_lining felt in-plane E 8.9e6 Pa, thickness 0.3 mm, nu 1/3: user-approved working value 2026-11-14, not a measured source"
echo "$(date -u +%TZ) lane done"
