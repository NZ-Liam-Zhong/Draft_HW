import json, sys
P = sys.argv[1]; r = json.load(open(P))
for c in r["success"]["checks"]:
    if c["measure"] == "containment" and c.get("predicate") == "OnTop":
        b = c["args"]["b"]; old = dict(xy=b["xy_ranges"], z=b["z_range"])
        b["xy_ranges"] = [-0.1537, -0.1193, 0.1537, 0.1193]; b["z_range"] = [0.0536, 0.0596]
        b["ontop_fixer2m"] = ("fixer2j plan step 3 (ruling 3), minor region tweak: the converted box (x +-0.0637 = shelf hull shrunk by the bin AABB half-size 0.165 at its authored yaw) "
          "only admits yellow_bin_1 stacked on left_shelf_yellow_bin (asset_0047, kinematic, x -0.42..-0.26). x now = shelf collision hull (world -0.5983..-0.1417) shrunk by the bin's true "
          "half-width 0.0746 -> world -0.5237..-0.2163 (offsets +-0.1537); y unchanged (+-0.1193); z = the native |base - surface| <= 3 mm: shelf top 0.520, bin base 0.0426 below its origin -> "
          "origin z 0.5596..0.5656 (offsets 0.0536..0.0596). old: %s" % json.dumps(old))
json.dump(r, open(P, "w"), indent=1); print("ok")
