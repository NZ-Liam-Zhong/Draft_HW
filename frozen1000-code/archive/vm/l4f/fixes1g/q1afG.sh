#!/bin/bash
# fixer1af queue G on l4h under Release M (level1 242f62f7, doab_eval 9187b244), packer isaac_pack_new.py 73a3fc43, bucket-verified bundles
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 36 ]; do sleep 30; done; }
echo "EVAL $(md5sum ~/rss/isaac_doab/level1.py ~/rss/isaac_doab/doab_eval.py isaac_pack_new.py | cut -c1-8 | tr "\n" " ")"
s=egoinfinity__f36866f85570478c99b916e5f4db2c24
for k in 1 2 3; do w; ./l1n_1af.sh $s a2/goal.json twin_l2 a2_l1m$k | grep -o "L1N.\{0,160\}"; done
s=egoinfinity__8c34603b0a7b428e915b277e776fe2e4
w; CFGD=cfg1af_b ./pg1af.sh m2 $s | grep -o "ISAAC_PACK.\{0,300\}" | sed "s/^/8c m2 /"
[ -f $s/m2/goal.json ] && for k in 1 2 3; do w; ./l1n_1af.sh $s m2/goal.json twin m2_l1s$k | grep -o "L1N.\{0,160\}"; done
s=openaoe__raw_019fe1f5-9ff8-4437-81b2-3a3592e656a1_seg_1__t0152
w; CFGD=cfg1n_c3 ./pg1af.sh m1 $s | grep -o "ISAAC_PACK.\{0,300\}" | sed "s/^/fe1f5 m1 /"
[ -f $s/m1/goal.json ] && for k in 1 2 3; do w; ./l1n_1af.sh $s m1/goal.json twin m1_l1s$k | grep -o "L1N.\{0,160\}"; done
echo Q1AFG_DONE
