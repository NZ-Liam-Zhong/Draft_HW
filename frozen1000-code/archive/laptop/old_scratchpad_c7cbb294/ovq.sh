#!/bin/bash
# ovq.sh SHORT... : t=0 overlap query on E package staged/ -> <pkg>/overlap_q.json (fixer2c)
for s in "$@"; do D=$(ls -d ~/rss/fixes2/E/*$s* | head -1); S=$D/staged
OMNI_KIT_ACCEPT_EULA=YES nice -n 5 timeout 900 ~/rss/isaac/bin/python ~/rss/fixes2/tools/overlap_q.py --bundle $S --task $S/doab/task_rss.json --info $S/doab/doab_info.json --out $D/overlap_q.json > $D/overlap_q.log 2>&1
echo "$(basename $D | cut -c1-16) $(grep -o 'OVQ.*' $D/overlap_q.log | tail -1)" >> ~/rss/fixes2/E/ovq.log; done
