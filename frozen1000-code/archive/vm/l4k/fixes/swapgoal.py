# Level 1 swap goal for a toner scene: new toner at the old toner's seated start pose (its snap joined), old toner at
# the new toner's resting start pose (its snap separate). Names from scene.py's two snaps; poses from the manifest.
import json, re, sys
d = sys.argv[1]
src = open(f"{d}/shipped/twin/scene.py").read()
snaps = re.findall(r"rss\.snap\(\s*'([^']+)'\s*,\s*'([^']+)'\s*,\s*'([^']+)'([^)]*)\)", src)
old = [s for s in snaps if "toner" in s[0] and "separate" not in s[3]][0]
new = [s for s in snaps if "toner" in s[0] and "separate" in s[3]][0]
m = json.load(open(f"{d}/shipped/isaac/manifest.json"))
desc = {x["name"]: x for x in m["mechanisms"]}
bp = m["body_poses_xyz_xyzw"]
po, pn = bp[desc[old[0]]["bodies"][1]], bp[desc[new[0]]["bodies"][1]]
goal = {"poses": {new[2]: pn[:3] and po, old[2]: pn}, "joints": {}, "mechanisms": {old[0]: "separate", new[0]: "snapped"}}
# keep the new toner's own orientation at the seat when its mated quat differs (use the mated quat)
q = desc[new[0]]["params"]["rel_pose"]["q"]
goal["poses"][new[2]] = list(po[:3]) + list(q)
json.dump(goal, open(f"{d}/swap_goal.json", "w"), indent=1); print(d, json.dumps(goal))
