#!/bin/bash
# fixer1t queue 5 on l4h (load < 36): 019fdbd0 standalone L1 on w2 goal; 5c4a7756 roll r3 (180 turn, rest fix) and r3n (no turn, overlap)
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
w; ./l1n.sh openaoe__raw_019fdbd0-1052-4d41-b956-89b9d005d93a_seg_1__t0000 w2/goal.json twin l1w2
w; TW=twin_roll PK=isaac_pack_new.py CFGD=cfg1t_r ./pg1n.sh r3 egoinfinity__5c4a7756929b483c8b1c59e1b05bf7ad | grep PILOT
w; TW=twin_roll PK=isaac_pack_new.py CFGD=cfg1t_r3n ./pg1n.sh r3n egoinfinity__5c4a7756929b483c8b1c59e1b05bf7ad | grep PILOT
echo QT5_DONE
