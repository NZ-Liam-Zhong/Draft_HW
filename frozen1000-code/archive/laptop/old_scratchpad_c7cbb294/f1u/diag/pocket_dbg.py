"""pocket_dbg.py DOAB OUTNPZ ITEM BAG -- level1 args...: run level1 unchanged; on each containment(ITEM,BAG) eval dump the
bag points + item collision centre + pocket above/below counts (last call kept in OUTNPZ; per-call summary printed)."""
import sys, json
doab, outnpz, item, bag = sys.argv[1:5]; rest = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, doab)
import numpy as np
calls = [0]
def _value(self, m, args):
    import doab_eval as de
    r = ORIG[0](self, m, args)
    try:
        if m == "containment" and args.get("a") == item and args.get("b") == bag:
            calls[0] += 1
            fr = self.body_of(item) or self.prim_of(item); fp, fq = self.pose(fr)
            _, allp, _ = self._collider_points_local(fr)
            c_w = de.qmat(fq) @ ((allp.min(axis=0) + allp.max(axis=0)) / 2) + fp
            bagp = np.asarray(self._bag_points_now, float); n = np.asarray(self._bag_normal, float)
            n_ax, r_ray = self._bag_axis(bag, self.deformable_of(bag), bagp)
            rel = bagp - c_w; al = rel @ n_ax; lat = np.linalg.norm(rel - np.outer(al, n_ax), axis=1)
            near = al[lat <= r_ray]
            vp = self.points(item)
            np.savez(outnpz, bag=bagp, centre=c_w, normal=np.asarray(n_ax), r=r_ray, item_pts=np.asarray(self.points(item, full=True)), vp=np.asarray(vp))
            if calls[0] in (1, 2) or calls[0] % 10 == 0:
                print("PDBG", calls[0], "val", json.dumps(r, default=str)[:120], "centre", np.round(c_w, 4).tolist(), "n", np.round(n_ax, 3).tolist(),
                      "r", round(float(r_ray), 4), "above", int((near > 0).sum()), "below", int((near < 0).sum()),
                      "minlat", round(float(lat.min()), 4), flush=True)
    except Exception as e:
        print("PDBG_ERR", e, flush=True)
    return r
ORIG = [None]
import level1 as L1
_sa = L1.start_app
def start_app(*a, **k):
    app = _sa(*a, **k)
    import doab_eval as de
    ORIG[0] = de.Scene._value; de.Scene._value = _value
    return app
L1.start_app = start_app
sys.argv = ["level1.py"] + rest
L1.main(rest)
