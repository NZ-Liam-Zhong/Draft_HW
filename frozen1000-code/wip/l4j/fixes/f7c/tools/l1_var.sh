#!/bin/bash
# fx7c: l1_var.sh SID SRCVER LABEL 'SPEC' -- vary cmp/SID/SRCVER/isaac, run level1 with the scene's saved goal
F=~/rss/fixes/f7c; C=$F/cmp/$1; O=$C/var/$3; mkdir -p $O
export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 DOAB_POSE_MAP_TIMEOUT_S=600
~/rss/isaac/bin/python $F/tools/vary.py $C/$2/isaac $O/isaac "$4" > $O/vary.log 2>&1 || { echo VARYFAIL; exit 1; }
timeout 1500 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $O/isaac --twin $C/src/twin --goal $C/goal/goal.json --out $O/l1 > $O/l1.log 2>&1
python3 $F/tools/l1sum.py $O/l1/level1_result.json | sed "s/^/L1VAR $3 /" | cut -c1-600
