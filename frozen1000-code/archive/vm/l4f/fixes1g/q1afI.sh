#!/bin/bash
# fixer1af queue I (Release M, packer 73a3fc43): 8c34603b bag_3 positions on wrapper_1 at -20 mm (cfg1af_p1..p4)
cd ~/rss/fixes1g; s=egoinfinity__8c34603b0a7b428e915b277e776fe2e4
for t in p1 p2 p3 p4; do CFGD=cfg1af_$t ./pg1af.sh $t $s >/dev/null; ~/rss/robosimstudio/.venv/bin/python - $s $t <<"PY"
import json,sys,os,numpy as np
s,t=sys.argv[1:3]; d=f"{s}/{t}"; r=json.load(open(d+"/pack_result.json")); g=r["gate"]; rs=r["release_settle"]
gf=d+"/goal.json" if os.path.exists(d+"/goal.json") else d+"/goal_GATE_FAILED.json"; G=json.load(open(gf))
P=np.load(d+"/"+G["deformable_points"]["ziplock_bag_3"]["file"]); W=np.load(d+"/"+G["deformable_points"]["packed_stock_bag_1"]["file"])
L=r.get("level1") or {}
print("RES",t,"gate",g["pass"],"inside",g.get("film_points_inside_items"),"drift %.4f"%rs["item_drift_m"]["/root/Robots/Asset_3/base"],"bag3 zmin %.4f wrap zmin %.4f"%(P[:,2].min(),W[:,2].min()),"L1",L.get("pass"),L.get("failing"))
PY
done; echo Q1AFI_DONE
