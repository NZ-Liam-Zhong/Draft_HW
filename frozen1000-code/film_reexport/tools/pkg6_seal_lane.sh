#!/bin/bash
# pkg6_seal_lane.sh <sid>...: per sid: fr_scene_test.sh with FR_TWIN_URL=test twin (seal strengths) on pipe faeb6dd5 -> verify_test; ACCEPTED -> publish_twinedit.sh
cd ~/rss/film_reexport; B=gs://rss-frozen1000-sync/film_reexport
for S in "$@"; do
  echo "$(date -u +%TZ) start $S"; gsutil -q -m rm -r $B/verify_test/$S/ 2>/dev/null
  [ -d src/$S ] && mv src/$S src_prev_pkg6_$S.local
  FR_TWIN_URL=$B/test_twins/$S/twin bash tools/fr_scene_test.sh $S 4 > logs/pkg6_$S.out 2>&1
  if gsutil -q stat $B/verify_test/$S/ACCEPTED; then bash tools/publish_twinedit.sh $S "seal break_force per point from scratch/f7c/seals/seals.json 9a22e938 (zip inner 6.178 N/15mm, BB/T 0014-2011)"
  else echo "$(date -u +%TZ) $S NOT ACCEPTED (verify_test/$S, logs/pkg6_$S.out)"; fi
done; echo "$(date -u +%TZ) lane done"
