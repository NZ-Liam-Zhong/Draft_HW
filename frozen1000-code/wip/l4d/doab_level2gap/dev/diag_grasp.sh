#!/bin/bash
# diag_grasp.sh SID K OBJS: read-only grasp diagnosis on a finished run_gap op's work dir (this VM).
SID=$1; K=$2; OBJS=$3
W=${DIAG_W:-~/rss/doab_level2gap/${SID}__g$K}
TW=~/rss/robosimstudio/examples/live/twins/${SID}__level2gap_g$K
CTX=$(ls -d $TW/doability/level2gap_run*/gap_ctx.json 2>/dev/null | head -1)
B=$W/src/isaac_film; [ -f $B/scene.usda ] || B=$W/src/isaac
O=~/rss/doab_level2gap/dev/dgrasp/${SID}__g$K; mkdir -p $O
[ -n "$CTX" ] || { echo "DIAGGRASP {\"error\": \"no gap_ctx for $SID g$K\"}"; exit 0; }
export OMNI_KIT_ACCEPT_EULA=YES GAP_CTX=$CTX DIAG_OBJS=$OBJS
timeout 900 ~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py --bundle $B --twin $TW --start-state $W/start_goal.json \
  --routine ~/rss/doab_level2gap/dev/diag_grasp.py --out $O --grippers 1 --max-seconds 30 > $O.log 2>&1
grep -h "DIAGGRASP" $O.log | sed 's/^.*DIAGGRASP /DIAGGRASP /'
