import json,sys
p=sys.argv[1]; z=float(sys.argv[2]); t=json.load(open(p)); n=0
for c in t["success"]["checks"]:
    if c["measure"]=="height" and c.get("pred_args",[None,None])[1]=="left_tag_stack_1":
        c["value_pre_fixer2f"]=c["value"]; c["value"]=round(z,4); n+=1
        c["source"]="OnTop base not below support surface (absolute world z at support pose); fixer2f: re-derived (frame origin z + z_range[0]) after user decision 2026-11-13 laid left_tag_stack_1 flat (option B)"
json.dump(t,open(p,"w"),indent=1); print("edited",n)
