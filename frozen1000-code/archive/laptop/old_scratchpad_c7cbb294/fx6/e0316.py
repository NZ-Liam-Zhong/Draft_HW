import json,shutil,os,copy
S="caryx__EM1-0316"; os.chdir(os.path.expanduser(f"~/rss/fixes6/{S}"))
if os.path.exists("staged_twin"): shutil.rmtree("staged_twin")
shutil.copytree("src/twin","staged_twin",ignore=shutil.ignore_patterns("*.npz","_twin_info*"))
t=json.load(open("src/twin/task.json")); c=t["success"]["checks"][1]
assert c["measure"]=="containment" and c["args"]=={"a":"green_bottle","b":"white_bowl"}
c["args"]["mode"]="full_object"
c["tweak_fixer6"]=("minor tweak (fixer3d Video_d76ec4df precedent): mode full_object, so containment is the share of the bottle's collision points in white_bowl's cavity. "
 "task notes define it as 'the fraction of bottle volume inside white_bowl ObjectSpec.cavity'; the default rigid test reads only the origin, which sits at the bottle bottom 4 mm below the cavity's lower face (0/1 value).")
json.dump(t,open("staged_twin/task.json","w"),indent=2); print("ok")
