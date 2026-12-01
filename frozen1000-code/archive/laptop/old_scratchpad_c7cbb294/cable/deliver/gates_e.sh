#!/bin/bash
# gates_e.sh (cable deploy 2026-11-07): verification + delivery gates with the DEPLOYED shared code on E, as rss.
D=/home/rss/rss/dev/cable/deliver; V=/home/rss/rss/dev/cable/verify; RN=/home/rss/rss/runner; mkdir -p $V
A=caryx__EM1-1076; B=openaoe__raw_019fd4f6-25db-422b-85d3-6c34d2ccd4ef_seg_1; C=openaoe__raw_019fd9ec-2e3d-472f-bfa3-9a774c34e41e_seg_2__t0000
lane1() {
  rm -rf $V/EM1-0310; mkdir -p $V/EM1-0310; rsync -a --exclude run /home/rss/rss/sources/caryx__EM1-0310/twin/ $V/EM1-0310/twin/
  bash $RN/build_check_e.sh $V/EM1-0310/twin 1 8951 > $V/EM1-0310.build.log 2>&1
  bash $RN/export_e.sh $V/EM1-0310/twin $V/EM1-0310/isaac 1 > $V/EM1-0310.export.log 2>&1
  bash $RN/export_e.sh $D/$A/twin $D/$A/isaac 1 > $D/$A.export.log 2>&1
}
lane2() {
  bash $RN/export_e.sh $D/$B/twin $D/$B/isaac 2 > $D/$B.export.log 2>&1
  bash $RN/export_e.sh $D/$C/twin $D/$C/isaac 2 > $D/$C.export.log 2>&1
  rm -rf $V/rope9ec; mkdir -p $V/rope9ec; rsync -a --exclude run $D/$C/twin/ $V/rope9ec/twin/
  bash $RN/build_check_e.sh $V/rope9ec/twin 2 8952 > $V/rope9ec.build.log 2>&1
}
lane1 & lane2 & wait; echo ALL_DONE > $D/gates.done
