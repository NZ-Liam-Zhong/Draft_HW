"""rows.json -> audit rows (id, body, object_kind, class, the task phrase or check, current_release)."""
import json, sys

d = json.load(open(sys.argv[1]))
# manual reading of the task text where the predicates/checks do not name the body (reviewed 2026-11-13)
OVR = {
    "compliant_bristle_bundle": ("A", "task: sweep the three crumpled tissues into the dustpan using the hand broom, and place the hand broom back on the table (bristles of the wielded broom; goal ontop(hand_broom_1, table_1))"),
    "hand_broom_1_bristles_comp": ("A", "task: Use the hand broom to sweep the three crumpled tissue pieces ... then place the hand broom on the table (bristles of the wielded broom)"),
    "hand_broom_flexible_bristles": ("A", "task: Sweep the crumpled tissue ... using the hand broom, then place the hand broom back on the countertop (bristles of the wielded broom)"),
    "broom_1_bristles": ("A", "task: use the hand broom to sweep both crumpled tissues into the dustpan (bristles of the wielded broom)"),
    "broom_filaments": ("A", "task: Sweep all crumpled tissue pieces ... using the hand broom, then place the broom on the table (bristles of the wielded broom)"),
    "blue_ring_011": ("A", "task: Sort blue, red, and black cylindrical rings from the central mixed bin into three separate bins by color (all rings; no check names this one)"),
    "red_ring_011": ("A", "task: Sort blue, red, and black cylindrical rings from the central mixed bin into three separate bins by color (all rings; no check names this one)"),
    "red_ring_012": ("A", "task: Sort blue, red, and black cylindrical rings from the central mixed bin into three separate bins by color (all rings; no check names this one)"),
    "cardboard_box": ("B", "stage: Pick part_1 from cardboard_box and place it into the rightmost compartment of yellow_bin_1 (source container; not moved)"),
    "green_towel": ("B", "final_success: No chip_fragments rest on the floor or on green_towel, and green_towel remains on table"),
    "sack_1": ("B", "task: Pick molded foam pads from the green woven sack ... (source container; not moved)"),
}
out = []
for r in d["rows"]:
    b = r["body"]
    if b in OVR:
        cls, why = OVR[b]
    elif r["A"]:
        cls, why = "A", "; ".join(dict.fromkeys(r["A"]))[:300]
    elif r["B"]:
        cls, why = "B", "; ".join(dict.fromkeys(r["B"]))[:300]
    else:
        cls, why = "C", "not named in task text, goals or checks" + (f" (text: {r['text'][0][:120]})" if r["text"] else "")
    out.append([r["id"], b, r["object_kind"] + " [" + r["sources"][0].split(":")[0] + "]", cls, why, r["release"]])
json.dump(out, sys.stdout)
