"""gx579_cover.py STAGED_DOAB : cover every native final condition of GX011579 (fixer2, 2026-11-13, round 2)."""
import json, math, sys
from pathlib import Path
D = Path(sys.argv[1]); t = json.loads((D / "task_rss.json").read_text())
PL = "/World/asset_0006/authored/base_link"; S1 = "/World/asset_0003/authored/base_link"; S2 = "/World/asset_0004/authored/base_link"; CB = "/World/asset_0001/authored/base_link"
d = (0.9131, -0.4078); n = (0.4078, 0.9131); ORIG = (0.4902, 0.3828, 0.7552)
t["success"]["checks"] = [c for c in t["success"]["checks"] if not c.get("cover_fixer2")]
add = []
for nm, s in (("strip_1", S1), ("strip_2", S2)):
    add.append({"measure": "containment", "args": {"a": s, "b": {"frame": CB, "xy_ranges": [-0.1653, -0.147, 0.1653, 0.147], "z_range": [-0.055, 0.125],
        "convention": "world-axis offsets [x0,y0,x1,y1] / [z0,z1] from frame body origin (RSS region_bounds)"}}, "op": "<=", "value": 0.0, "hold_s": 1.0,
        "cover_fixer2": True, "source": f"native final condition 1: '{nm} outside cardboard_box' (box footprint, floor to 70 mm above its rim)"})
# strip_1 in the rear-right section of the bed: centre past the bed's mid-depth toward the guide (rear normal n) and past
# its mid-length to the right (d; right as seen from the open front, facing the guide)
mid = (0.2915 * d[0] + 0.5244 * n[0], 0.2915 * d[1] + 0.5244 * n[1], 0.7125)
mid_b = [round(mid[i] - ORIG[i], 4) for i in range(3)]
for ax, what in ((n, "rear half (toward the guide)"), (d, "right half")):
    add.append({"measure": "height", "args": {"a": S1, "b": PL, "point_a": [0, 0, 0], "point_b": mid_b, "axis": [ax[0], ax[1], 0.0]},
                "op": ">=", "value": 0.0, "hold_s": 1.0, "cover_fixer2": True,
                "source": f"native final condition 2: 'strip_1 rests on the rear right section of machine_platen under the upper overhang': its centre in the bed's {what}; bed centre = platen body {mid_b}; under the overhang = on the bed (OnTop region)"})
add.append({"measure": "upright", "args": {"a": S2}, "op": ">=", "value": round(math.cos(math.radians(5)), 5), "hold_s": 1.0, "cover_fixer2": True,
            "source": "native final condition 3: 'strip_2 rests flat on the grooved surface' (its normal within 5 deg of vertical; flush on the guide = the aligned_with_guide checks)"})
t["success"]["checks"] += add
t["native_coverage_fixer2"] = {
    "on_top(strip_1/strip_2, machine_platen)": "containment on the bed region + height (bed level)",
    "aligned_with_guide(strip_2, machine_platen)": "2 guide-face distance checks + yaw check",
    "Both strip_1 and strip_2 are outside cardboard_box and resting stably on machine_platen.": "2 not-inside(cardboard_box) checks + OnTop; 'stably' = Level 1 stability",
    "strip_1 rests on the rear right section of machine_platen under the upper overhang.": "2 landmark checks (rear half, right half of the bed) + OnTop on the bed under the overhang",
    "strip_2 rests flat on the grooved surface of machine_platen and is aligned flush against the rear guide stop.": "upright(strip_2) + guide checks + OnTop",
    "The robot grippers have released both strip_1 and strip_2.": "excluded_actor_clause: concerns the robot, not the scene state; a goal-state check cannot measure it (Level 2 checks release)"}
(D / "task_rss.json").write_text(json.dumps(t, indent=1))
# goal: strip_2 flush on the guide over the left part of the bed, strip_1 flush on the guide to its right (rear right)
HALF_W2, BED, FACE = 0.0321, 0.700, 0.5944
def pose(across, along):
    x = along * d[0] + across * n[0]; y = along * d[1] + across * n[1]; yaw = math.atan2(-d[0], d[1])
    return [round(x, 5), round(y, 5), round(BED + 0.0025, 5), 0.0, 0.0, round(math.sin(yaw / 2), 6), round(math.cos(yaw / 2), 6)]
g = {"poses": {"strip_2": pose(FACE - HALF_W2 - 0.0005, 0.0715 + 0.1213 - 0.003), "strip_1": pose(FACE - 0.0345 - 0.0005, 0.0715 + 0.1213 - 0.003 + 0.2426 + 0.004)},
     "joints": {}, "mechanisms": {}}
(D / "goal_fixer2.json").write_text(json.dumps(g, indent=1)); print(json.dumps(g)); print(len(t["success"]["checks"]), "checks")
