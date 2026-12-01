# candidate Level 1 goals for an eval package OnTop(subject, support): subject origin on a grid along the support
# region long axis (authored orientation kept), z = region floor + 0.012 (rest height + 2 mm)
import json, sys
s, subj = sys.argv[1], sys.argv[2]
t = json.load(open(f"{s}/doab/task_rss.json")); info = json.load(open(f"{s}/doab/doab_info.json"))
c = [c for c in t["success"]["checks"] if c["measure"] == "containment" and c["pred_args"][0] == subj][0]
b = c["args"]["b"]; sup = c["pred_args"][1]; o = info["objects"][sup]["world_origin"]
x0, y0, x1, y1 = b["xy_ranges"]; z = o[2] + b["z_range"][0] + 0.012
n = 7; long_x = (x1 - x0) >= (y1 - y0)
for k in range(n):
    f = (k + 0.5) / n
    x = o[0] + (x0 + f * (x1 - x0) if long_x else (x0 + x1) / 2)
    y = o[1] + ((y0 + y1) / 2 if long_x else y0 + f * (y1 - y0))
    json.dump({"poses": {subj: [round(x, 4), round(y, 4), round(z, 4)]}, "joints": {}, "mechanisms": {}}, open(f"{s}/doab/goal_c{k}.json", "w"))
print(s, "support", sup, "long_x", long_x)
