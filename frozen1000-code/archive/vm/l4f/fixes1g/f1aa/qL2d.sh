#!/bin/bash
# fixer1aa: 2dc16d71 re-gate on Release L (q2 setup: twin_d95 + cfg1p, deployed packer), then standalone L1 on the freshly synced accepted bundle
# usage: qL2d.sh RUNNAME (a fresh name per run; existing dirs are not removed)
cd ~/rss/fixes1g/egoinfinity__2dc16d710a1942b8bec0a8cfe82b0f5f || exit 1; o=${1:?run name}; [ -e "$o" ] && { echo "EXISTS $o"; exit 2; }
mkdir -p acc_bundle/isaac; gcloud storage rsync -r -q --delete-unmatched-destination-objects gs://rss-frozen1000-sync/film_reexport/out/egoinfinity__2dc16d710a1942b8bec0a8cfe82b0f5f/isaac acc_bundle/isaac
P=~/rss/fixes1g; S=$P/egoinfinity__2dc16d710a1942b8bec0a8cfe82b0f5f
echo "BUNDLE $(md5sum acc_bundle/isaac/scene.usda | cut -c1-8) eval $(md5sum ~/rss/isaac_doab/doab_eval.py | cut -c1-8) l1 $(md5sum ~/rss/isaac_doab/level1.py | cut -c1-8) packer $(md5sum $P/isaac_pack_new.py | cut -c1-8)"
cd $P; OMNI_KIT_ACCEPT_EULA=YES timeout 2400 ~/rss/isaac/bin/python isaac_pack_new.py --bundle $S/acc_bundle/isaac --twin $S/twin_d95 --goal $S/ref_doab/goal.json --out $S/$o --doab ~/rss/isaac_doab --l1-even-if-gate-fails --cfg cfg1p/egoinfinity__2dc16d710a1942b8bec0a8cfe82b0f5f.json > $S/$o.log 2>&1
echo "PACK $o $(grep ISAAC_PACK $S/$o.log | cut -c1-900)"
if [ -f $S/$o/goal.json ]; then mkdir -p $S/${o}_l1
  OMNI_KIT_ACCEPT_EULA=YES timeout 1200 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $S/acc_bundle/isaac --twin $S/twin_d95 --goal $S/$o/goal.json --out $S/${o}_l1/level1 > $S/${o}_l1/l1.log 2>&1
  echo "L1ACC $(grep -o "DOAB_RESULT.\{0,400\}" $S/${o}_l1/l1.log)"; fi
echo QL2D_DONE
