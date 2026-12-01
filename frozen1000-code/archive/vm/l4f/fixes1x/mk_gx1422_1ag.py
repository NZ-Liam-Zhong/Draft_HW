import json, sys
d = sys.argv[1]
p = d + "/scene.py"; s = open(p).read()
old = "scene.add(rss.bag(name='plastic_bag',entity='protective_bag',size=(.23,.22),cells=(30,28),at=(.19,.185,TOP+.0035),"
assert s.count(old) == 1
s = s.replace(old, "# fixer1ag (coordinator ruling, GX011422): bag 230x220 -> 330x300 mm, the source ratio (t006: bag ~1.35x the device it\n"
              "# encloses; the 181x241 mm device did not fit a 230 mm pocket). Capacity geometry fix (6dd5c6df precedent); cells kept.\n"
              "scene.add(rss.bag(name='plastic_bag',entity='protective_bag',size=(.33,.30),cells=(30,28),at=(.19,.188,TOP+.0035),")
open(p, "w").write(s)
tp = d + "/task.json"; t = json.load(open(tp))
checks = t["success"]["checks"]
mv = [c for c in checks if c.get("measure") == "containment" and (c.get("args") or {}).get("b") == "plastic_bag"]
assert len(mv) == 1
t["success"]["checks"] = [c for c in checks if c not in mv]
clause = "The black device is placed in the clear plastic bag, and the bagged device is packed in the product box."
t["level2_checks_fixer2"] = [{"predicate": "bagged_in_box", "clause": clause, "check": mv[0],
                              "also": "device in bag AND bag in box together (the bag folded around the device inside the snug carton)"}]
t["native_coverage_fixer2"] = {clause: "Level 2: level2_checks_fixer2[bagged_in_box] (containment black_device in plastic_bag >= 0.9, "
    "hold 1 s, unchanged). user decision 2026-11-14: film folds are Level 2; bagged-in-box needs film folds (fixer1ag analysis: "
    "source t000/t006/t012 -- the bag is ~1.35x the device and goes with it into a carton that fits the device snugly (twin interior "
    "186x246 mm vs device 181x241 mm, 2.5 mm/side), so the bag must fold around the device inside the box). Level 1 keeps the rigid "
    "part: device and cable in the box, box closure; the bag is left unpacked."}
json.dump(t, open(tp, "w"), indent=2)
print("ok", len(t["success"]["checks"]))
