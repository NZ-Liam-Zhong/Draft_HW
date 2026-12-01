# fixer1al bug fix (2026-11-14): a nested bag moved rigidly by move_item (grid align rotation / layout shift inside its outer bag) kept
# its OLD bag_frame, so the start-clearance check boxed its soft contents and its own film in a stale frame (in GX011128 the contents
# are turned ~79 deg against that frame -> inflated AABB -> false "tent only -11 mm clear"). The frame now moves with the bag points.
import sys
p = sys.argv[1]; s = open(p).read()
old = """        if name in new_points:
            P_ = new_points[name]
            if R is not None:
                P_ = about + (P_ - about) @ R.T
            new_points[name] = P_ + dw
"""
new = """        if name in new_points:
            P_ = new_points[name]
            if R is not None:
                P_ = about + (P_ - about) @ R.T
            new_points[name] = P_ + dw
            if name in bag_frame:  # fixer1al: the nested bag's frame moves with it (the clearance check reads its contents in it)
                _c0f, _Bmf = bag_frame[name]
                if R is not None:
                    _c0f, _Bmf = about + R @ (_c0f - about), R @ _Bmf
                bag_frame[name] = (_c0f + dw, _Bmf)
"""
assert s.count(old) == 1
s = s.replace(old, new)
open(p, "w").write(s)
print("patched")
