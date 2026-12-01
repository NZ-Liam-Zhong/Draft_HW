"""ed15510.py TASK_RSS : fixer2e check edits for eval_2__15510 (parse correction, OnTop window tolerance, relative heights)"""
import json, sys
P = sys.argv[1]; t = json.load(open(P)); ch = t["success"]["checks"]
assert len(ch) == 16 and ch[12]["pred_args"] == ["black_box_1", "white_clock_1"] and ch[14]["pred_args"] == ["black_box_1", "black_box_2"]
removed = ch[12:16]; ch = ch[:12]
t["parse_corrections_fixer2"] = {"removed_checks": removed, "native_predicates": ["OnTop(black_box_1,white_clock_1)", "OnTop(black_box_1,black_box_2)"],
    "reason": "fixer2e parse correction: OnTop(black_box_1, white_clock_1) and OnTop(black_box_1, black_box_2) were misparsed from the final-condition sentence "
              "('stack the rectangular devices beside them'); they invert native goal OnTop(white_clock_1, black_box_1) (box_1 cannot be both under and on clock_1). "
              "The stacking clause stays fully checked by checks 4-11 (box_1 on table_cloth, clock_1 on box_1, box_2 on clock_1, clock_2 on box_2)."}
TOL = 0.005
for i in (0, 2):
    r = ch[i]["args"]["b"]["xy_ranges"]; old = list(r)
    for lo, hi in ((0, 2), (1, 3)):
        a, b = sorted((r[lo], r[hi]))
        if b - a < 2 * TOL: c = (a + b) / 2; r[lo], r[hi] = round(c - TOL, 4), round(c + TOL, 4)
    ch[i]["xy_ranges_before_fixer2e"] = old
    ch[i]["threshold_fixer2e"] = "zero-width OnTop origin window (equal-diameter hull-in-hull footprint) given +-5 mm: a stacked equal-diameter cylinder within 5 mm of centred is on top; off the support still fails"
for i in (1, 3, 5, 7, 9, 11):
    h, c = ch[i], ch[i - 1]; assert h["measure"] == "height" and c["measure"] == "containment" and h["pred_args"] == c["pred_args"]
    fr = c["args"]["b"]["frame"]; v = c["args"]["b"]["z_range"][0]
    h["value_before_fixer2e"] = h["value"]; h["args"] = {"a": h["args"]["a"], "b": fr}; h["value"] = v
    h["source"] = (f"OnTop base not below support surface: origin z(a) - origin z(support {fr}) >= {v} (the paired OnTop window's lower z offset) "
                   f"(fixer2e: was absolute world z >= {h['value_before_fixer2e']} at the authored support pose; made relative as on 82bc)")
t["success"]["checks"] = ch
json.dump(t, open(P, "w"), indent=1)
for i, c in enumerate(ch): print(i, c["measure"], c["pred_args"], c["args"].get("b") if c["measure"] == "height" else c["args"]["b"]["xy_ranges"], c["value"])
