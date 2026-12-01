import sys
p=sys.argv[1]; s=open(p).read()
old="""                    frac = float(box_inside(pts).mean()) if self._bag_pocket(pts.mean(axis=0))[0] else 0.0
"""
assert s.count(old)==1
s=s.replace(old,old+"""                    det["F1AH_DBG"] = {"centroid": [round(float(v), 5) for v in pts.mean(axis=0)], "pocket_counts": self._pocket_dbg,
                                       "pts_lo": [round(float(v), 5) for v in pts.min(axis=0)], "pts_hi": [round(float(v), 5) for v in pts.max(axis=0)],
                                       "in_box": float(box_inside(pts).mean()), "in_box_1mm": float(box_inside(pts, 0.001).mean())}
""")
open(p,"w").write(s); print("patched")
