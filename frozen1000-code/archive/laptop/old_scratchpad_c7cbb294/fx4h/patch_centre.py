# fixer4h: cfg "centre_items": [bags] -> always centre the items' block in that bag (u and v); same items, same bag (layout tweak, recorded)
import sys
p=sys.argv[1]; s=open(p).read()
a="""        if min(wings.values()) <= hh / 0.97:
            # the items' block sits against a seam"""
assert s.count(a)==1
s=s.replace(a,"""        _force_c = bag in (cfg.get("centre_items") or [])
        if min(wings.values()) <= hh / 0.97 or _force_c:
            # the items' block sits against a seam""")
b="""            du_ = ((ulo + uhi) - (fu0 + fu1)) / 2 if min(wings["u0"], wings["u1"]) <= hh / 0.97 else 0.0
            dv_ = ((vlo + vhi) - (fv0 + fv1)) / 2 if min(wings["v0"], wings["v1"]) <= hh / 0.97 else 0.0"""
assert s.count(b)==1
s=s.replace(b,"""            du_ = ((ulo + uhi) - (fu0 + fu1)) / 2 if (_force_c or min(wings["u0"], wings["u1"]) <= hh / 0.97) else 0.0
            dv_ = ((vlo + vhi) - (fv0 + fv1)) / 2 if (_force_c or min(wings["v0"], wings["v1"]) <= hh / 0.97) else 0.0""")
open(p,"w").write(s)
print("ok")
