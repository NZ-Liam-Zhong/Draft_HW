import sys
p = sys.argv[1]; s = open(p).read()
old = '''        pad = float(_os.environ.get("RSS_SOFT_CONTACT_PAD_M", "1e-3"))
        prim.CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float).Set(r)'''
new = '''        pad = float(_os.environ.get("RSS_SOFT_CONTACT_PAD_M", "1e-3"))
        if prim.GetTypeName() == "TetMesh" and _os.environ.get("RSS_SOFT_VOLUME_REST_M"):  # dev/foam experiment knob
            r = float(_os.environ["RSS_SOFT_VOLUME_REST_M"])
        prim.CreateAttribute("physxCollision:restOffset", Sdf.ValueTypeNames.Float).Set(r)'''
assert s.count(old) == 1
open(p, "w").write(s.replace(old, new))
print("ok")
