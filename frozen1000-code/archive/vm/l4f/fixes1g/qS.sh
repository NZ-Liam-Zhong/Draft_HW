#!/bin/bash
# fixer1n serial queue on l4h: ONE Isaac job at a time, each waits for 1-min load < 30
cd ~/rss/fixes1g
w(){ while [ $(cut -d. -f1 /proc/loadavg) -ge 30 ]; do sleep 30; done; }
P=isaac_pack_1n4.py
w; PK=$P CFGD=cfg1n ./pg1n.sh c1 egoinfinity__8c34603b0a7b428e915b277e776fe2e4 | grep PILOT
w; ./l1n.sh openaoe__raw_019feb95-354e-4a98-94d3-a0ebcebf02b2_seg_1__t0275 ref_doab/goal.json twin_l2 l2ref
w; TW=twin_l2 PK=$P CFGD=cfg1n ./pg1n.sh c1 openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2 | grep PILOT
w; ./l1n.sh openaoe__raw_019ff0a1-d518-4f14-9aea-ec79f79e41c9_seg_1__t0193 ref_doab/goal.json twin_l2 l2ref
w; ./l1n.sh openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2 ref_doab/goal.json twin_l2 l2ref
w; PK=$P CFGD=cfg1n_h ./pg1n.sh h1 egoinfinity__c03acad4ef67418c87288feba57915d3 | grep PILOT
w; PK=$P CFGD=cfg1n_c2 ./pg1n.sh c2 openaoe__raw_019fe1f5-9ff8-4437-81b2-3a3592e656a1_seg_1__t0152 | grep PILOT
w; PK=$P CFGD=cfg1n_j ./pg1n.sh j1 openaoe__raw_019fe1eb-aad4-4acd-8507-d0d1cceace02_seg_1__t0076 | grep PILOT
w; PK=$P CFGD=cfg1n_i ./pg1n.sh i1 egoinfinity__bec580c84f284541a2bdf99997ce1c5b | grep PILOT
w; TW=twin_l2 PK=$P CFGD=cfg1n_i ./pg1n.sh i1 egoinfinity__f36866f85570478c99b916e5f4db2c24 | grep PILOT
w; PK=$P CFGD=cfg1n_g ./pg1n.sh g1 egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8 | grep PILOT
w; PK=$P CFGD=cfg1n_g ./pg1n.sh g1 egoinfinity__raw_81aae0002258 | grep PILOT
w; PK=$P CFGD=cfg1n_c3 ./pg1n.sh c3 openaoe__raw_019fe1f5-9ff8-4437-81b2-3a3592e656a1_seg_1__t0152 | grep PILOT
w; PK=$P CFGD=cfg1n_i ./pg1n.sh i1 egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382 | grep PILOT
echo QS_DONE
