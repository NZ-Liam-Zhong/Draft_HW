#!/bin/bash
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
mkdir -p cfg1n_j; S=openaoe__raw_019fe1eb-aad4-4acd-8507-d0d1cceace02_seg_1__t0076
echo '{"grid": {"blue_pouch": {"cols": 1, "rows": 1, "layers": 3}}, "why": "fixer1n layout tweak: the two 3 mm files stacked on the soft cotton sachet, centred in the pouch (sachet is a soft bag item: draped, not held)"}' > cfg1n_j/$S.json
w; PK=isaac_pack_1n4.py CFGD=cfg1n_j ./pg1n.sh j1 $S | grep PILOT
echo QJ_DONE
