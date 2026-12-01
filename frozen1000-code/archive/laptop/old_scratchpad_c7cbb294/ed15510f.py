"""ed15510f.py TASK_RSS : fixer2f frame fix for checks 4-5 (table_cloth asset root resolves to origin z=0)"""
import json, sys, shutil, os
P = sys.argv[1]
if not os.path.exists(P + ".pre_f2f"): shutil.copy(P, P + ".pre_f2f")
t = json.load(open(P)); ch = t["success"]["checks"]
for i in (4, 5):
    c = ch[i]; assert c["pred_args"] == ["black_box_1", "table_cloth"], c["pred_args"]
    if c["measure"] == "containment":
        assert c["args"]["b"]["frame"] == "/World/asset_0009"; c["args"]["b"]["frame"] = "/World/asset_0009/authored/base_link"
    else:
        assert c["args"]["b"] == "/World/asset_0009"; c["args"]["b"] = "/World/asset_0009/authored/base_link"
    c["frame_fix_fixer2f"] = ("frame was the table_cloth asset root /World/asset_0009, which resolves to the world origin (z=0); re-derived against its body "
                              "/World/asset_0009/authored/base_link (pose (-0.04,-0.04,0.7144), identity rotation, the frame the offsets were taken from: "
                              "z_range[0] 0.0403 = cloth slab half-thickness); offsets unchanged")
json.dump(t, open(P, "w"), indent=1); print("ok")
