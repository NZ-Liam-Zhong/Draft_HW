import sys
p = sys.argv[1]; L = open(p).read().split("\n")
# drop the npy rest-shape lines (variant 1)
L = [l for l in L if "curtain_rest_isaac.npy" not in l and "Rest shape = where the hung curtain" not in l and "authored flat-folded sheet was pulled" not in l]
s = "\n".join(L)
old = "  verts.append((x,.025*math.sin(i*math.pi/3),1.7*j/26))"
assert old in s
s = s.replace(old, "  verts.append((x,.025*math.sin(i*math.pi/3),1.67*j/26))  # 1.67 m drop: hem 40 mm clear of the floor (fixer2 2026-11-13)")
old2 = "asset=AssetSpec(path=curtain_path),pose=to_work((0.,.66,-.73)),"
assert old2 in s
s = s.replace(old2, "asset=AssetSpec(path=curtain_path),pose=to_work((0.,.66,-.70)),")
open(p, "w").write(s); print("ok")
