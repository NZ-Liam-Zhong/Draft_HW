#!/bin/bash
# seat_try.sh FID BODY TAG [settle_probe extra args] : copy staged -> TAG/staged, damped settle of the scene, set BODY to its settled pose, run rest5 gate (fixer2d)
F=$1; B=$2; TG=$3; shift 3; D=~/rss/fixes2/E/$F; W=$D/$TG; rm -rf $W; mkdir -p $W; cp -a $D/staged $W/; P=$W/staged
[ -n "$PRE" ] && ~/rss/isaac/bin/python ~/rss/fixes2/tools/setpose.py $P/scene.usda $B $PRE "pre-pose $TG" 2>&1 | grep -v Warn
run(){ OMNI_KIT_ACCEPT_EULA=YES nice -n 5 timeout 600 ~/rss/isaac/bin/python "$@"; }
A="--bundle $P --task $P/doab/task_rss.json --info $P/doab/doab_info.json"
run ~/rss/fixes2/tools/settle_probe.py $A --twin $P --prefix $B "$@" --out $W/sp.json > $W/sp.log 2>&1
POSE=$(~/rss/isaac/bin/python -c "import json;print(*json.load(open('$W/sp.json'))['final']['$B'])" 2>/dev/null | tail -1)
~/rss/isaac/bin/python ~/rss/fixes2/tools/setpose.py $P/scene.usda $B $POSE "settled start pose ($TG: $*)" 2>&1 | grep -v Warn
run ~/rss/isaac_doab/measure_start.py $A --seconds 5 --out $W/rest5 > $W/rest5.log 2>&1
python3 -c "import json;r=json.load(open('$W/rest5/measure_start.json'));print('$TG',r['stable'],r['finite'],str(r['worst_motion_after_settle'])[:160])"
