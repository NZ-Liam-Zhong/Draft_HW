import json, copy, sys
W = sys.argv[1]
TAG = "fix4a-r4 (2026-11-29)"

def load(s): return json.load(open(f"{W}/{s}/task.json"))
def save(s, d): json.dump(d, open(f"{W}/{s}/task.json", "w"), indent=2)
out = {}

# 1. eval_4: one region, z top = 3-disc stack + tolerance
s = "eval_4__raw_343c4d385157"; d = load(s)
c0 = d["success"]["checks"][0]
old = copy.deepcopy(c0)
regs = c0["args"]["check"]["args"]["b"]
assert isinstance(regs, list) and len(regs) == 3
xh = max(abs(r["xy_ranges"][0]) for r in regs); yh = max(abs(r["xy_ranges"][1]) for r in regs)
c0["args"]["check"]["args"]["b"] = {
    "frame": "/World/scene_0/asset_yellow_bin_1/base_link",
    "xy_ranges": [-xh, -yh, xh, yh],
    "z_range": [-0.032, 0.028],
    "note": ("fix4a-r4: one region for all 3 parts (the 3 per-part boxes were the same compartment-3 origin box, "
             "union kept: +-%.4f/+-%.4f); z top raised from +0.008 to +0.028 (world 0.4095 -> 0.4295) = the origin of "
             "the 3rd flat disc in a 3-disc stack: cavity floor 0.3645 + 2.5 x 0.020 m disc thickness (doab_info "
             "subject_origin_above_base 0.010) = 0.4145, + 15 mm tolerance (hull floor acts ~4 mm high, observed "
             "stacked origins 0.3785/0.3985, 3rd ~0.4185-0.4205). Still 13 mm under the rim 0.4425." % (xh, yh)),
}
c0["tier"] = "CORE"
d.setdefault("fix4", []).append(f"{TAG}: containment region = one compartment-3 origin box with z top +0.028 (3-disc stack height + 15 mm) so three discs lying flat ('upright' = lying flat, unchanged) can stack; was 3 identical boxes with z top +0.008 (3rd stacked origin 0.4205 > 0.4095)")
save(s, d); out[s] = {"old": old, "new": c0}

# 2. openaoe: beside = apart to nearest pile part <= 0.30 m
s = "openaoe__raw_019fe473-d6cf-476e-9a4b-219e7cf5eae3_seg_1__t0000"; d = load(s)
ch = d["success"]["checks"]
i = next(k for k, c in enumerate(ch) if c.get("measure") == "distance" and c["args"].get("b") == "parts_pile")
old = copy.deepcopy(ch[i])
new = {"hold_s": 1.0, "holds_at_start": True, "tier": "CORE", "measure": "apart",
       "args": {"a": "finished_strip", "b": "parts_pile"}, "op": "<=", "value": 0.30, "units": "m",
       "note": ("fix4a-r4: 'beside the pile' = least surface gap from the strip to the NEAREST pile part (apart, "
                "over all pile bodies) <= 0.30 m. The pile is 2116 bodies over 0.45 x 0.40 m, so the old origin "
                "distance <= 0.2 m to the pile origin put the strip inside the pile edge. Margin from the clip: the "
                "finished strip stays where the clip has it ('lies farther to the left', final 'placed with the "
                "finished pieces'), closest-point gap 0.257 m, so 0.30 m (not 0.10 m). Not overlapping: rigid "
                "colliders cannot interpenetrate in a stable settled state; the centre-outside-pile-box test is "
                "DETAIL. holds_at_start true: the strip is not moved; it qualifies the CORE clip_strip_link "
                "change-check (the new set is linked onto this strip).")}
ch[i] = new
d.setdefault("detail_checks", []).append({
    "tier": "DETAIL", "measure": "outside", "args": {"a": "finished_strip", "b": "parts_pile"},
    "op": ">=", "value": 1.0, "hold_s": 1.0,
    "note": "fix4a-r4: 'beside, not in the pile': the strip's centre outside the pile's bounding box (union AABB of its parts)"})
d.setdefault("fix4", []).append(f"{TAG}: beside-the-pile CORE = apart(finished_strip, parts_pile) <= 0.30 m (nearest pile part; clip places the strip at 0.257 m) replacing origin distance <= 0.2 m; outside(pile box) added as DETAIL")
save(s, d); out[s] = {"old": old, "new": new}

# 3. eval_1: on-edge counts CORE -> DETAIL
s = "eval_1__e77b8baf86e146188f6bf05daa75271f"; d = load(s)
ch = d["success"]["checks"]
up = [c for c in ch if c["args"]["check"]["measure"] == "upright"]
assert len(up) == 2
old = copy.deepcopy(up)
d["success"]["checks"] = [c for c in ch if c["args"]["check"]["measure"] != "upright"]
moved = []
for c in up:
    c = copy.deepcopy(c); c["tier"] = "DETAIL"
    c["note"] = (c.get("note", "") + " | fix4a-r4 (comb precedent, user-approved simplify): moved from CORE; the 7 hubs are "
                 "~60 mm across x ~25 mm thick and compartments 4+5 are 57 mm wide, so at most 4 fit on edge; scored only.").lstrip(" |")
    moved.append(c)
d.setdefault("detail_checks", []).extend(moved)
d.setdefault("not_modelled", []).append("hubs on edge: compartment geometry fits at most 4 on edge; orientation scored as DETAIL.")
d.setdefault("fix4", []).append(f"{TAG}: CORE = counts in compartment 4 (>=2) and 5 (>=5) only; the two on-edge upright counts (|cos|<=0.4226, >=2 / >=5) moved to DETAIL")
save(s, d); out[s] = {"old": old, "new_core": d["success"]["checks"], "moved_to_detail": moved}
json.dump(out, open(f"{W}/r4_changes.json", "w"), indent=1)
print("ok")
