import sys
p = sys.argv[1]; s = open(p).read()
# 1. after the inset, fit the rest offsets of volume bodies near another volume body
old = '''        if moved:
            pq = np.array(pq, copy=True)
            for name, pts in moved.items():
                pq[parts_of[name]] = pts.astype(pq.dtype)
            self.counts["soft_overlap_inset_bodies"] = len(moved)
'''
new = '''        if moved:
            pq = np.array(pq, copy=True)
            for name, pts in moved.items():
                pq[parts_of[name]] = pts.astype(pq.dtype)
                bodies[name] = (np.asarray(pts, np.float64), bodies[name][1])
            self.counts["soft_overlap_inset_bodies"] = len(moved)
        # PhysX also blasts volume deformables that start much closer than their rest distance (restOffset_a +
        # restOffset_b): 15 pads 0.2 mm apart flew 1.7 m at 0.5 mm offsets and stood (6 mm) at 0.05 mm; 0.8 mm
        # apart stood at 0.5 mm. So a volume body near another starts with restOffset = SHARE x that clearance.
        if _os.environ.get("RSS_SOFT_VOLUME_REST_FIT", "1") != "0":
            from .soft_inset import clearances

            share = float(_os.environ.get("RSS_SOFT_VOLUME_REST_SHARE", "0.45"))
            floor = float(_os.environ.get("RSS_SOFT_VOLUME_REST_FLOOR_M", "2.5e-5"))
            fit = {}
            for name, d in clearances(bodies).items():
                if np.isfinite(d):
                    fit[name] = max(floor, share * max(d, 0.0))
            self.soft_volume_rest_fit = fit
            if fit:
                self.counts["soft_volume_rest_fit"] = len(fit)
'''
assert s.count(old) == 1
s = s.replace(old, new)
# 2. apply in _volume_deformable (offsets never raised above what _deformable_offsets chose)
old2 = '''        self._deformable_offsets(prim, 1e-3)  # a volume's surface is its boundary: a thin layer, not a radius
'''
new2 = '''        self._deformable_offsets(prim, 1e-3)  # a volume's surface is its boundary: a thin layer, not a radius
        fit = getattr(self, "soft_volume_rest_fit", {}).get(getattr(spec, "name", None))
        if fit is not None:
            from pxr import Sdf as _Sdf

            r0 = float(prim.GetAttribute("physxCollision:restOffset").Get())
            c0 = float(prim.GetAttribute("physxCollision:contactOffset").Get())
            r = min(r0, float(fit))
            prim.GetAttribute("physxCollision:restOffset").Set(r)
            prim.GetAttribute("physxCollision:contactOffset").Set(c0 - 2.0 * (r0 - r))
'''
assert s.count(old2) == 1
s = s.replace(old2, new2)
old3 = '''            "soft_overlap_inset": getattr(self, "soft_overlap_inset", {}),'''
s = s.replace(old3, old3 + '''
            "soft_volume_rest_fit_m": {k: round(float(v), 7) for k, v in getattr(self, "soft_volume_rest_fit", {}).items()},''')
open(p, "w").write(s)
print("ok")
