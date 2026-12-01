#!/bin/bash
# f5v.sh TAG PKGDIR TASK INFO GOAL... : before/after (mass patch) start + rest5 + level1 per goal on an eval package (fixer5)
T=$1; P=$2; TK=$3; IN=$4; shift 4; W=~/rss/fixes/f5/work/$T; PY=~/rss/isaac/bin/python; D=~/rss/isaac_doab
mkdir -p $W; rm -rf $W/pkg_before $W/pkg_after $W/before $W/after
cp -r $P $W/pkg_before; cp -r $P $W/pkg_after
mkdir -p $W/goals; for g in "$@"; do cp $g $W/goals/; done
$PY ~/rss/fixes/f5/f5_mass.py $W/pkg_after/scene.usda > $W/patch.json 2>/dev/null
diff -u $W/pkg_before/scene.usda $W/pkg_after/scene.usda > $W/scene.diff
export OMNI_KIT_ACCEPT_EULA=YES
for w in before after; do B=$W/pkg_$w; O=$W/$w; mkdir -p $O
  nice -n 5 timeout 1500 $PY $D/measure_start.py --bundle $B --task $TK --info $IN --out $O/start > $O/start.log 2>&1
  nice -n 5 timeout 1500 $PY $D/measure_start.py --bundle $B --task $TK --info $IN --seconds 5 --out $O/rest5 > $O/rest5.log 2>&1
  for g in $W/goals/*.json; do n=$(basename $g .json)
    nice -n 5 timeout 1800 $PY $D/level1.py --bundle $B --task $TK --info $IN --goal $g --out $O/l1_$n > $O/l1_$n.log 2>&1
  done
done
echo done > $W/DONE
