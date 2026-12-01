import sys,json
s_dir=sys.argv[1]; p=s_dir+"/staged/twin/scene.py"; s=open(p).read()
old="""        p.append(cylinder(.0055,.0005,(x,y,.0224),DARK,collide=False,finish=matte))"""
new="""        # fixer3 2026-11-13: the four rubber feet collide and stand 4 mm proud (were 1 mm, visual only), so the
        # face-up phone rests on its feet, not on the snapped battery cover (3 mm proud) or the seated screw heads
        p.append(cylinder(.0055,.002,(x,y,.0235),DARK,finish=matte))"""
assert s.count(old)==1; open(p,"w").write(s.replace(old,new))
g=json.load(open(s_dir+"/l1_ref/doability/goal.json")); json.dump(g,open(s_dir+"/goal_orig.json","w"))
dz=0.0013
for k,v in g["poses"].items():
    if k in ("phone_base","handset","battery_pack","battery_cover","handset_plug") or k.startswith("base_screw_2") or k.startswith("base_screw_4") or "/root/Mechanisms/base_screw_2" in k or "/root/Mechanisms/base_screw_4" in k:
        v[2]+=dz; print("raised",k)
json.dump(g,open(s_dir+"/goal_fixed.json","w"),indent=1)
print(sorted(g["poses"]))
