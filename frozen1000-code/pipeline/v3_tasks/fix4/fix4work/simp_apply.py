import json, copy, sys
W = sys.argv[1]
TAG = "fix4 TASK-SIMPLIFY (2026-11-29, user-approved)"


def load(s): return json.load(open(f"{W}/{s}/task.orig.json"))
def save(s, d): json.dump(d, open(f"{W}/{s}/task.json", "w"), indent=2)


def set_fix4(d, text):
    if isinstance(d.get("fix4"), list):
        d["fix4"].append(text)
    elif d.get("fix4"):
        d["fix4"] = [d["fix4"], text]
    else:
        d["fix4"] = text


def core_tier(checks):
    for c in checks:
        c.setdefault("tier", "CORE")


def to_detail(c, why):
    c = copy.deepcopy(c)
    c["tier"] = "DETAIL"
    c["note"] = (c.get("note", "") + " | " + why).lstrip(" |")
    return c


out = {}

# 1. b9f27076: bag upright count CORE -> DETAIL
s = "egoinfinity__b9f270766e6b4618bb9c15c7273aa4b2"; d = load(s)
ch = d["success"]["checks"]
up = [c for c in ch if c.get("measure") == "count" and c["args"].get("check", {}).get("measure") == "upright"]
assert len(up) == 1
old = copy.deepcopy(d["success"]["checks"])
d["success"]["checks"] = [c for c in ch if c is not up[0]]
core_tier(d["success"]["checks"])
mv = to_detail(up[0], f"{TAG}: moved from CORE; the floppy film bags cannot free-stand in this 64 mm bin, so 'upright' is scored only. Bands-in-bags (3 counts) and bags-in-left-bin stay CORE.")
d.setdefault("detail_checks", []).append(mv)
d.setdefault("not_modelled", []).append("upright: floppy film bags can't free-stand in this 64 mm bin; upright scored as DETAIL")
set_fix4(d, f"{TAG}: CORE = 3 bands in each bag (3 counts) + 3 bags in the left-bin region + no_object_off_surface; bag upright count (>=3, upright>=0.8) moved to DETAIL. Goal may still need in-sim packing (packing agent).")
save(s, d); out[s] = {"old_core": old, "new_core": d["success"]["checks"], "moved_to_detail": [mv]}

# 2. 39fc7ea2: pouch upright count CORE -> DETAIL
s = "egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8"; d = load(s)
ch = d["success"]["checks"]
up = [c for c in ch if c.get("measure") == "count" and c["args"].get("check", {}).get("measure") == "upright"]
assert len(up) == 1
old = copy.deepcopy(ch)
d["success"]["checks"] = [c for c in ch if c is not up[0]]
core_tier(d["success"]["checks"])
mv = to_detail(up[0], f"{TAG}: moved from CORE; the floppy film pouches cannot free-stand in this bin, so 'upright' is scored only. Ties-in-pouches (5 counts) and pouches-in-left-bin stay CORE.")
d.setdefault("detail_checks", []).append(mv)
d.setdefault("not_modelled", []).append("upright: floppy film pouches can't free-stand in this bin; upright scored as DETAIL")
set_fix4(d, f"{TAG}: CORE = >=18 ties in each pouch (5 counts) + 5 pouches in the left-bin region + no_object_off_surface; pouch upright count (>=5, upright>=0.85) moved to DETAIL. Goal needs in-sim packing (packing agent): control has 10/7/12/11/6 ties per pouch.")
save(s, d); out[s] = {"old_core": old, "new_core": d["success"]["checks"], "moved_to_detail": [mv]}

# 3. GX011091: beads at their pegs (small region per peg) CORE; full seating -> DETAIL
s = "egoinfinity__GX011091_0a2ee8fd9f1e"; d = load(s)
ch = d["success"]["checks"]
i = next(k for k, c in enumerate(ch) if c.get("measure") == "count" and c["args"].get("prefix") == "blue_bead_")
old_c = copy.deepcopy(ch[i])
pegs = old_c["args"]["check"]["args"]["b"]
assert len(pegs) == 12 and all(p.startswith("target_peg_") for p in pegs)
new = {
    "hold_s": 1.0, "holds_at_start": False, "tier": "CORE", "name": "beads_at_pegs",
    "measure": "count",
    "args": {"prefix": "blue_bead_", "check": {"measure": "containment", "args": {"b": [
        {"frame": p, "xy_ranges": [-0.002, -0.002, 0.002, 0.002], "z_range": [-0.0026, 0.0014]} for p in pegs]},
        "op": ">=", "value": 1.0}},
    "op": ">=", "value": 12, "units": "items",
    "note": (f"{TAG}: a blue bead AT each target peg: bead origin (its centre; bead 3 mm, bore r 0.85 mm) inside a "
             "small box on the peg axis, +-2 mm in x/y (<= 2.8 mm radial; peg pitch 3 mm, so a bead on a neighbour "
             "peg is outside) and z -2.6..+1.4 mm about the peg origin (world 0.7510..0.7550 = resting at board level: "
             "seated origin 0.7535 on the 0.752 board top; a bead perched on a peg tip sits >= 0.7567). Same 12 pegs as "
             "the old seated-containment check; counted over the blue_bead_ group (any bead on any peg; two beads cannot "
             "share one peg box at board level). Replaces CORE containment-in-peg (fully seated), now DETAIL: the "
             "exported beads fit the pegs with zero clearance and nudges pop them off."),
}
ch[i] = new
core_tier(ch)
mv = to_detail(old_c, f"{TAG}: moved from CORE (fully seated on the peg); zero-clearance bead/peg export: nudges pop beads off, so seating is scored only. CORE is the bead at its peg at board level.")
d.setdefault("detail_checks", []).append(mv)
d.setdefault("not_modelled", []).append("seating: zero-clearance bead/peg export; seating scored as DETAIL")
set_fix4(d, f"{TAG}: CORE = 12 blue beads each at a target peg (origin within +-2 mm xy of the peg axis, at board level) + tweezers at rest (unchanged) + no_object_off_surface; the fully-seated containment-in-peg count moved to DETAIL.")
save(s, d); out[s] = {"old": old_c, "new": new, "moved_to_detail": [mv]}

# 4. GX011136: roller into box (+ end flaps closed) CORE; bagging -> DETAIL
s = "egoinfinity__GX011136_48ba5de1c9ed"; d = load(s)
ch = d["success"]["checks"]; old = copy.deepcopy(ch)
bagc = [c for c in ch if c.get("measure") == "containment" and (c["args"].get("a"), c["args"].get("b")) in
        (("foot_roller", "plastic_bag"), ("plastic_bag", "cardboard_box"))]
assert len(bagc) == 2
det = d["detail_checks"]
rb = [c for c in det if c.get("measure") == "containment" and c["args"] == {"a": "foot_roller", "b": "cardboard_box"}]
fl = [c for c in det if c.get("measure") == "joint_position" and c["args"].get("joint") in ("left_flap_hinge", "right_flap_hinge")]
assert len(rb) == 1 and len(fl) == 2
promoted = []
for c in rb + fl:
    det.remove(c)
    c = copy.deepcopy(c); c["tier"] = "CORE"
    if c["measure"] == "containment":
        c["note"] = f"{TAG}: promoted from DETAIL: the task is now 'put the roller into its cardboard box'."
    else:
        c["note"] = (f"{TAG}: promoted from DETAIL: end flap closed (rigid carton hinge; goal angle "
                     f"{'-' if c['op'] == '<=' else ''}1.55 rad, threshold within ~6 deg). The lid_hinge check stays DETAIL "
                     "(the instruction names the end flaps).")
    promoted.append(c)
keep = [c for c in ch if not any(c is b for b in bagc)]
core_tier(keep)
d["success"]["checks"] = promoted + keep
moved = [to_detail(c, f"{TAG}: moved from CORE; the box is too small for the sealed bag (scene sizing), bagging removed from the task.") for c in bagc]
det.extend(moved)
d["not_modelled"] = [x for x in d.get("not_modelled", []) if x != "end_flap_fold"]
d["not_modelled"].append("bagging: box too small for the sealed bag (scene sizing); bagging removed from the task")
set_fix4(d, f"{TAG}: task = put the roller into its cardboard box and close the end flaps. CORE = containment(foot_roller, cardboard_box) + left/right flap hinges closed (<=-1.45 / >=1.45 rad) + no_object_off_surface; roller-in-bag and bag-in-box moved to DETAIL; 'end_flap_fold' label removed (the flaps are rigid hinges, now graded).")
save(s, d); out[s] = {"old_core": old, "new_core": d["success"]["checks"], "moved_to_detail": moved}

# 5. openaoe 019fec67: tie ON the card (88898040 precedent) replaces encircles
s = "openaoe__raw_019fec67-113d-4fab-a7fd-7bd767947f38_seg_2"; d = load(s)
ch = d["success"]["checks"]
i = next(k for k, c in enumerate(ch) if c.get("measure") == "encircles")
old_c = copy.deepcopy(ch[i])
n1 = {"measure": "distance", "args": {"a": "hair_tie", "b": "display_card"}, "op": "<=", "value": 0.0475, "units": "m",
      "hold_s": 1.0, "holds_at_start": False, "tier": "CORE", "name": "tie_at_card",
      "note": (f"{TAG}: the hair tie sits at the display card: tie centroid within 47.5 mm of the card centroid (card is "
               "95 x 137 mm, half the short side = 47.5 mm; 88898040 precedent). Replaces encircles(hair_tie, display_card): "
               "the tie asset is a 47 mm ring, too small to loop around the card.")}
n2 = {"measure": "apart", "args": {"a": "hair_tie", "b": "display_card"}, "op": "<=", "value": 0.01, "units": "m",
      "hold_s": 1.0, "holds_at_start": False, "tier": "CORE", "name": "tie_touches_card",
      "note": (f"{TAG}: proximity/contact: the hair tie's closest point within 10 mm of the card (apart = closest point "
               "pair; 88898040 precedent). Encircle/wrap itself is not modelled.")}
ch[i:i + 1] = [n1, n2]
core_tier(ch)
old_c["note"] = f"{TAG}: original CORE encircles(hair_tie, display_card); the tie asset (47 mm ring) is too small to encircle the 137 mm card. Kept for record only; never gates."
d.setdefault("not_modelled_checks", []).append(old_c)
d.setdefault("not_modelled", []).append("encircles: tie asset too small to encircle card; graded as the tie on and touching the card")
set_fix4(d, f"{TAG}: CORE encircles(hair_tie, display_card) (unpassable: 47 mm ring vs 95 x 137 mm card) -> tie centroid <= 47.5 mm from the card centroid + apart(hair_tie, display_card) <= 10 mm; encircles -> not_modelled. Card-in-right-tray distance unchanged.")
save(s, d); out[s] = {"old": old_c, "new": [n1, n2]}

# 6. eval_1 a176627b: sweep fragments onto the floor
s = "eval_1__a176627b349448d986a061aa612e60ba"; d = load(s)
ch = d["success"]["checks"]; assert len(ch) == 1
old_c = copy.deepcopy(ch[0])
items = old_c["args"]["items"]; assert len(items) == 6
new = {"hold_s": 1.0, "holds_at_start": False, "tier": "CORE", "name": "fragments_on_floor", "measure": "count",
       "args": {"items": items, "check": {"measure": "height", "args": {"frame": "world"}, "op": "<=", "value": 0.06}},
       "op": ">=", "value": 6, "units": "items",
       "note": (f"{TAG}: task changed by the user to sweeping the fragments off the table onto the floor. All 6 chip "
                "fragments at floor level: origin world z <= 0.06 m (floor top z 0.0: physics.json floor_z, room_floor "
                "collider top 0.0; same +60 mm band as the fixer2 room_floor top region). The table top is 0.750 and the "
                "chair seat (tucked under the table) 0.451, so a fragment left on the table or on the chair fails. "
                "Start: fragments at 0.750..0.754 (fails at start).")}
d["success"]["checks"] = [new]
mv = to_detail(old_c, f"{TAG}: moved from CORE; 'off the table' is implied by the floor-level CORE (one CORE per meaning).")
det = d["detail_checks"]
sup = [c for c in det if c.get("predicate") == "not_on" and (c.get("pred_args") or [None, None])[1] == "room_floor"]
assert len(sup) == 6
for c in sup:
    det.remove(c)
    c["note"] = (c.get("note", "") + f" | {TAG}: superseded: the task now puts the fragments ON the floor; kept for record only, never scored.").lstrip(" |")
d.setdefault("not_modelled_checks", []).extend(sup)
det.append(mv)
d["instruction"] = "Sweep the broken orange chip fragments off the glass tabletop onto the floor so the table surface is clear."
d["no_discriminating_core"] = False
d["no_discriminating_core_note"] = (d.get("no_discriminating_core_note", "") + f" | {TAG}: superseded: the new floor-level CORE fails at the start (fragments on the table at 0.750 m).").lstrip(" |")
set_fix4(d, f"{TAG}: instruction changed to sweeping the fragments onto the floor. CORE = count(6 chip fragments, origin world z <= 0.06 m) >= 6; old outside(table) count -> DETAIL; the 6 DETAIL not_on(chip, room_floor) checks (now contradicting the task) -> not_modelled_checks (record only). No no_object_off_surface check exists in this task (generator skipped it: doab_info has no start poses), so there was nothing to exclude. NEEDS GOAL: the current goal rests the fragments on the chair seat (z 0.454), not the floor.")
save(s, d); out[s] = {"old": old_c, "new": new, "moved_to_detail": [mv], "detail_superseded_n": len(sup)}

json.dump(out, open(f"{W}/simp_changes.json", "w"), indent=1)
print("ok")
