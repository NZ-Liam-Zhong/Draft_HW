import json, sys, shutil, os
# e77b_ybounds2.py TASK_RSS : fixer2m correction of the ruling 2(a) row bounds: wall minus the parts' true min origin->hull support distance
P = sys.argv[1]
if not os.path.exists(P + ".pre_f2m"): shutil.copy(P, P + ".pre_f2m")
r = json.load(open(P)); n = 0
for c in r["success"]["checks"]:
    if c["measure"] == "containment" and c.get("comp_fixer2"):
        for q in c["args"]["b"]["compartments"]:
            q["xy_ranges"][1] = -0.0452; q["xy_ranges"][3] = 0.0459
        c["args"]["b"]["ybounds_fixer2m"] = ("fixer2m correction of ybounds_fixer2l (same rule: inner wall minus the part's origin-to-face distance): the parts' collision hulls "
            "(colfix, 16 each) are 14.6-15.1 mm across at their thinnest (3-6 deg off the PCA thin axis; the 17.3 mm PCA thickness is set by a few outlying points) and the "
            "body origin is off-centre, so the least origin->hull support-plane distance over part_1..7 and all directions is 5.5 mm, not 8.65 mm. Bounds = -0.0507+0.0055 / "
            "0.0514-0.0055 = -0.0452 / +0.0459. Evidence: L1 settle f2m s0, part_1 rests with its hull flush on the -y wall (hull s_min 0.0000 mm) and its origin at body y -0.0442, "
            "which the old -0.0420 bound rejected. x ranges unchanged, so compartments still do not overlap.")
        n += 1
json.dump(r, open(P, "w"), indent=1); print("containment checks updated", n)
