#!/bin/bash
# tf2 (05fb206e) DRY kit re-exports of the 2 fixer-kit bundles (same twin+goal+base as their 12:0x Z kit runs); results verify_kit/<sid>/, out/ untouched
cd ~/rss/film_reexport/kit_tf2
for s in egoinfinity__raw_3696cdb0f993 openaoe__raw_019fd9b5-c183-4da9-849d-b200dca44619_seg_2; do
  echo "$(date -u +%TZ) start $s"; KIT_DRY=1 bash ../kit/publish_fix.sh $s $s/twin $s/goal_used.json $s > $s/run.out 2>&1; echo "$(date -u +%TZ) $s exit $? $(grep RESULT $s/run.out | tail -1)"; done
