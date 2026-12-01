#!/bin/bash
# run.sh FID GOAL : install f2e/staged/scene.usda into staged (backup scene.usda.pre_f2e once), ovq + fx (fixer2e)
F=$1; G=$2; D=~/rss/fixes2/E/$F; cd $D
[ -f staged/scene.usda.pre_f2e ] || cp staged/scene.usda staged/scene.usda.pre_f2e
cp f2e/staged/scene.usda staged/scene.usda
~/rss/fixes2/tools/ovq.sh ${F#*__}
~/rss/fixes2/tools/fx.sh $F $D/$G
echo "F2EDONE $F $(date -u +%H:%MZ)" >> ~/rss/fixes2/f2e/run.log
