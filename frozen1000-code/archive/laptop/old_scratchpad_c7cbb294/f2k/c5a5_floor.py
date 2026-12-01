import json, sys, shutil, os
# c5a5_floor.py TASK_RSS : add the "No spools or containers spilled onto the floor" checks (fixer2l, ruling 1)
P = sys.argv[1]
if not os.path.exists(P + ".pre_f2l"): shutil.copy(P, P + ".pre_f2l")
r = json.load(open(P)); C = r["success"]["checks"]
C[:] = [c for c in C if not c.get("floor_fixer2l")]
FL = "/World/asset_0039/authored/base_link"   # workspace_floor, origin z -0.02, top z 0 (= +0.02 in its frame), +-1.2 m
BX = (-0.2078, 0.0329, 0.1678, 0.3697)        # cardboard_box collision AABB xy (world = floor frame xy)
def ring(ztop):
    z = [0.02 - 0.005, 0.02 + ztop]
    x0, y0, x1, y1 = BX
    return {"any_of": [
        {"frame": FL, "xy_ranges": [-1.2, -1.2, x0, 1.2], "z_range": z},
        {"frame": FL, "xy_ranges": [x1, -1.2, 1.2, 1.2], "z_range": z},
        {"frame": FL, "xy_ranges": [x0, -1.2, x1, y0], "z_range": z},
        {"frame": FL, "xy_ranges": [x0, y1, x1, 1.2], "z_range": z}],
        "convention": "workspace_floor top band (top -5 mm to top +%d mm) in the floor BODY frame, minus the cardboard_box footprint (its collision AABB xy), as 4 rectangles; any_of = max" % round(ztop * 1000)}
SRC = 'fixer2l (coordinator ruling, same precedent as 019ff656 / a176): retained source clause "No spools or containers (cardboard_box, yellow_compartment_bin) are spilled or knocked onto the floor."'
add = []
for i in range(1, 13):
    nm = "extra_box_spool_%02d" % i; a = "/World/asset_%04d/authored/base_link" % (26 + i)
    add.append({"measure": "containment", "args": {"a": a, "b": ring(0.060)}, "op": "<=", "value": 0.0, "hold_s": 1.0,
                "floor_fixer2l": True, "predicate": "not_on", "pred_args": [nm, "workspace_floor"],
                "source": SRC + "; not_on(%s, workspace_floor): its origin is not in the floor's top band (to +60 mm, the a176 band; a spool lies flat at +12 mm, on edge at +36 mm) outside the cardboard box it rests in" % nm})
add.append({"measure": "containment", "args": {"a": "/World/asset_0001/authored/base_link", "b": ring(0.236)}, "op": "<=", "value": 0.0, "hold_s": 1.0,
            "floor_fixer2l": True, "predicate": "not_on", "pred_args": ["yellow_compartment_bin", "workspace_floor"],
            "source": SRC + "; not_on(yellow_compartment_bin, workspace_floor): its origin is not in the floor's top band to +236 mm (its largest half-extent 231 mm + 5 mm, so on the floor in any orientation counts; on its stand the origin is at +398 mm) outside the cardboard box footprint"})
add.append({"measure": "upright", "args": {"a": "/World/asset_0000/authored/base_link"}, "op": ">=", "value": 0.7071, "hold_s": 1.0,
            "floor_fixer2l": True, "predicate": "not_knocked_over", "pred_args": ["cardboard_box"],
            "source": SRC + "; the cardboard box STARTS on the floor (source: 'Brown cardboard box on the floor'), so 'knocked onto the floor' for it means tipped over: its +z within 45 deg of world up (judgement: on its side = 90 deg)"})
C.extend(add)
json.dump(r, open(P, "w"), indent=1); print("checks now", len(C), "added", len(add))
