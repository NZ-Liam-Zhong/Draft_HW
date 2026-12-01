D=$HOME/rss/fixes6/egoinfinity__GX011440_ca0ba802db9d; cd $D; rm -rf level1 l1.log status n1 n2 n3 start
run(){ OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 nice -n 5 timeout 2400 ~/rss/isaac/bin/python "$@"; }
for r in n1 n2 n3; do mkdir -p $r; run ~/rss/isaac_doab/level1.py --bundle $D/src/isaac --twin $D/src/twin --goal $D/src/level1/doability/goal.json --out $D/$r/level1 > $D/$r/l1.log 2>&1; echo "$r rc=$?" >> status; done
run ~/rss/isaac_doab/measure_start.py --bundle $D/src/isaac --twin $D/src/twin --out $D/start > $D/start.log 2>&1; echo "START rc=$?" >> status
echo DONE >> status
