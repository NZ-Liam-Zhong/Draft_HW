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
            bagp = np.asarray(self._bag_points_now, float)
            n_ax, r_ray = self._bag_axis(bag, self.deformable_of(bag), bagp)
            P = np.asarray(self.link_origins(item), float) if self.is_family(item) else np.atleast_2d(self.origin(item))
            out = []
            for x in P:
                rel = bagp - x; al = rel @ n_ax; lat = np.linalg.norm(rel - np.outer(al, n_ax), axis=1); near = al[lat <= r_ray]
                out.append((int((near > 0).sum()), int((near < 0).sum()), round(float(al[lat <= r_ray].max()) if len(near) else -1, 4), round(float(al[lat <= r_ray].min()) if len(near) else 1, 4)))
            np.savez(outnpz, bag=bagp, pts=P, normal=np.asarray(n_ax), r=r_ray)
            if calls[0] in (1, 2) or calls[0] % 20 == 0:
                print("PDBG", calls[0], "val", json.dumps(r, default=str)[:60], "n", np.round(n_ax, 3).tolist(), "r", round(float(r_ray), 4),
                      "pts_z", np.round(P[:, 2], 4).tolist(), "above/below/maxal/minal", out, flush=True)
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
