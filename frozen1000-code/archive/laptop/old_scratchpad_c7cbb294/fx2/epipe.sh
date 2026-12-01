#!/bin/bash
# epipe.sh FID PKGNAME GOAL : E package: staged copy (package files + staged/doab), measure_start + level1 (fixer2)
F=$1; P=~/rss/fixes/E_pkgs/$2; G=$3; D=~/rss/fixes2/$F; S=$D/staged
mkdir -p $D/shipped $S
[ -z "$NOCOPY" ] && for f in BENCHMARK_STATUS.json deps original overlap_audit.json result.json review.json scene.usda task_definition.json; do [ -e $P/$f ] && cp -r $P/$f $D/shipped/ ; [ -e $P/$f ] && cp -r $P/$f $S/ ; done
rm -rf $D/after; mkdir -p $D/after
OMNI_KIT_ACCEPT_EULA=YES nice -n 5 ~/rss/isaac/bin/python ~/rss/isaac_doab/measure_start.py --bundle $S --task $S/doab/task_rss.json --info $S/doab/doab_info.json --out $D/after/start > $D/after/start.log 2>&1
OMNI_KIT_ACCEPT_EULA=YES nice -n 5 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $S --task $S/doab/task_rss.json --info $S/doab/doab_info.json --goal $G --out $D/after/level1 > $D/after/level1.log 2>&1
python3 ~/rss/fixes/r3_verify.py $F $D/after/summary.json start=$D/after/start level1=$D/after/level1 > /dev/null 2>&1
echo "EPIPEDONE $(date -u +%H:%MZ)" >> $D/pipe.log
