import shutil,os,re
S="openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2"; src,dst=f"{S}/twin_l2",f"{S}/twin_w86"
if os.path.exists(dst): shutil.rmtree(dst)
shutil.copytree(src,dst,ignore=shutil.ignore_patterns("*.npz","_twin_info*","__pycache__"))
p=f"{dst}/scene.py"; s=open(p).read()
a="def sleeve(name,at,angle=0.,loaded=True,settle=0):\n    return scene.add(SleeveSpec(name=name,size=(.130,.073),"
assert s.count(a)==1
s=s.replace(a,"def sleeve(name,at,angle=0.,loaded=True,settle=0,size=(.130,.073)):\n    return scene.add(SleeveSpec(name=name,size=size,")
b="sleeve('pe_bag',(.34,-.18,.0065),angle=1.4,loaded=False)"
assert s.count(b)==1
s=s.replace(b,"# fixer1q 2026-11-13 capacity precedent: the task bag measured ~85 mm wide in the source (bag width/device length 1.09 at t=78 s)\n"+b[:-1]+",size=(.130,.086))")
open(p,"w").write(s); print("ok")
