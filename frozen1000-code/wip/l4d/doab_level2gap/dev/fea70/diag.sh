#!/bin/bash
# diag_pinch on 019fea70 g1 (staged code2: connector 9a492907 + mech_prims a13cf3fe); read-only after the slide
S=openaoe__raw_019fea70-73ec-438e-8b8a-d2be2896ee3c_seg_2__t0156; D=~/rss/doab_level2gap/dev/fea70
TW=~/rss/robosimstudio/examples/live/twins/${S}__level2gap_g1; W=$D/root/${S}__g1
O=$D/dpinch_${DP_TAG:-a}; rm -rf $O; mkdir -p $O
python3 - $TW/doability/level2gap_run4/gap_ctx.json $O <<"P"
import json,sys
c=json.load(open(sys.argv[1])); c["level2gap_dir"]="/home/test/rss/doab_level2gap/dev/fea70/code2"; c["out"]=sys.argv[2]
json.dump(c,open(sys.argv[2]+"/gap_ctx.json","w"))
P
export OMNI_KIT_ACCEPT_EULA=YES GAP_CTX=$O/gap_ctx.json
timeout 5400 nice -n 5 ~/rss/isaac/bin/python ~/rss/isaac_doab/level2/level2.py --bundle $W/src/isaac_film --twin $TW --start-state $W/start_goal.json \
  --routine $D/diag_pinch.py --out $O --grippers 1 --max-seconds 400 > $O.log 2>&1
echo "DPDONE rc=$?" >> $O.log
