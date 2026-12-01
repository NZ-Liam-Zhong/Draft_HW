#!/bin/bash
cd ~/rss/fixes1c; s=egoinfinity__3cf90ff98f704793b93d4211ebeebdcd
OMNI_KIT_ACCEPT_EULA=YES timeout 2400 ~/rss/isaac/bin/python isaac_pack_1l.py --bundle $PWD/$s/film/isaac --twin $PWD/$s/twin --goal $PWD/$s/ref_doab/goal.json --out $s/reg1l --doab ~/rss/isaac_doab > $s/reg1l.log 2>&1
echo "REG $(grep ISAAC_PACK $s/reg1l.log | cut -c1-300)"; echo REG_DONE
