#!/bin/bash
# fixer1n: regression of the test packer isaac_pack_1n4.py on 2 passing scenes (after my l4g triage chain: one Isaac job on l4g)
cd ~/rss/fixes1c
until grep -q Q1G3_DONE q1g3.out 2>/dev/null; do sleep 30; done
s=egoinfinity__3cf90ff98f704793b93d4211ebeebdcd
OMNI_KIT_ACCEPT_EULA=YES timeout 2400 ~/rss/isaac/bin/python isaac_pack_1n4.py --bundle $PWD/$s/film/isaac --twin $PWD/$s/twin --goal $PWD/$s/ref_doab/goal.json --out $s/reg1n --doab ~/rss/isaac_doab > $s/reg1n.log 2>&1
echo "REG $s $(grep ISAAC_PACK $s/reg1n.log | cut -c1-300)"
s=egoinfinity__449cf5695ec648e19bddc96c6adde6a2
OMNI_KIT_ACCEPT_EULA=YES timeout 2400 ~/rss/isaac/bin/python isaac_pack_1n4.py --bundle /home/test/rss/film_reexport/out/egoinfinity__449cf5695ec648e19bddc96c6adde6a2/isaac --twin $PWD/$s/twin --goal $PWD/$s/ref_doab/goal.json --cfg cfg/$s.json --out $s/reg1n --doab ~/rss/isaac_doab > $s/reg1n.log 2>&1
echo "REG $s $(grep ISAAC_PACK $s/reg1n.log | cut -c1-300)"
echo REG1N_DONE
