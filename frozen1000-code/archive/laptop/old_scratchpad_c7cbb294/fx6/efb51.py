import json,os,shutil,copy
os.chdir(os.path.expanduser("~/rss/fixes/egoinfinity__fb51a9f7eedf4d93a69f933dcc7d5662"))
if not os.path.exists("staged/twin/task.json.pre_fixer6"): shutil.copy("staged/twin/task.json","staged/twin/task.json.pre_fixer6")
t=json.load(open("staged/twin/task.json.pre_fixer6")); ch=t["success"]["checks"]; fs=t["final_state"][1]
keep=[];L2=t.setdefault("level2_checks_fixer2",[])
for c in ch:
    if c["measure"]=="distance" and c["args"].get("point_a")=="flap_tip_centroid":
        c=copy.deepcopy(c); c["level2_fixer6"]=("moved from Level 1 unchanged: user decision 2026-11-14: film folds are Level 2 (the 'flaps folded over' film state is a held clause: "
          "the film cannot hold a crease and RSS does not model film plasticity; a settled 180 deg lip springs back 2.7-4.6 cm, fixer4i pack12)")
        L2.append({"predicate":"flap_folded","clause":fs,"check":c,"note":"certified at Level 2 (flap tip within 0.30 m of the closed end while folded/held, hold 1 s), never dropped or weakened; fixer6 2026-11-14, user decision"})
    else: keep.append(c)
t["success"]["checks"]=keep
t.setdefault("native_coverage_fixer2",{})[fs]="Level 2: level2_checks_fixer2[flap_folded] x5 (distance flap_tip_centroid-closed_end_centroid <= 0.30 per bag); user decision 2026-11-14: film folds are Level 2"
json.dump(t,open("staged/twin/task.json","w"),indent=2)
c=json.load(open("pack_cfg.json")); c.pop("fold_after_pack",None); c["why_nofold"]="fixer6 2026-11-14: user decision, film folds are Level 2 -> no fold in the L1 goal (packed, unfolded)"
json.dump(c,open("pack_cfg_nofold.json","w"),indent=1)
print(len(ch),"->",len(keep),"L2",len(L2))
