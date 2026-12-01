#!/bin/bash
# l1run.sh <base> <goal.json> <outname> [toolkit_dir]: L1 + start in runs/<base>/<outname>
B=$1; GOAL=$2; OUT=$3; TK=${4:-$HOME/rss/isaac_doab}
D=~/rss/agents/tri2/runs/$B; cd $D || exit 1
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y DOAB_POSE_MAP_TIMEOUT_S=${PMT:-2400} DOAB_POSE_MAP_RETRY_TIMEOUT_S=${PMT:-2400}
PY=~/rss/isaac/bin/python
mkdir -p $OUT
timeout ${L1TO:-1500} $PY $TK/level1.py --bundle ${BUNDLE:-isaac} --twin ${TWIN:-twin} --goal $GOAL --out $OUT/level1 > $OUT/l1.log 2>&1
timeout 900 $PY $TK/measure_start.py --bundle ${BUNDLE:-isaac} --twin ${TWIN:-twin} --out $OUT/start > $OUT/start.log 2>&1
echo DONE > $OUT/done
