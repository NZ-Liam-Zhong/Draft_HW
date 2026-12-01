import json, sys, shutil, os
# e77b_ybounds.py TASK_RSS : ruling 2(a) minor region tweak: compartment boxes' row-direction (body y) bounds from the measured inner walls
P = sys.argv[1]
if not os.path.exists(P + ".pre_f2l"): shutil.copy(P, P + ".pre_f2l")
r = json.load(open(P)); n = 0
for c in r["success"]["checks"]:
    if c["measure"] == "containment" and c.get("comp_fixer2"):
        for q in c["args"]["b"]["compartments"]:
            q["xy_ranges"][1] = -0.0420; q["xy_ranges"][3] = 0.0427
        c["args"]["b"]["ybounds_fixer2l"] = ("row-direction (body y) bounds = the bin's inner -y / +y walls (one collision box tilted 8 deg, walls shared by all 5 compartments), "
            "measured over the part-centre height band (body z -0.012..0.010; most inward -y wall -0.0507, +y wall 0.0514 at that band), minus half the part thickness (8.65 mm): "
            "-0.0420 / +0.0427 (coordinator-approved minor region tweak, ruling 2(a); was -0.0395 / +0.0372..0.0392 from the floor-cell edges). x ranges unchanged, so no compartment overlap.")
        n += 1
json.dump(r, open(P, "w"), indent=1); print("containment checks updated", n)
