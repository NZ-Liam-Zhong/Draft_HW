"""link_pocket_dbg.py DOAB OUTJSON BAG ITEM[,ITEM..] -- level1 args: run level1 unchanged (evaluator 2); on every
containment(ITEM,BAG) eval record per-link pocket-test detail. Keeps the LAST call per item (end of hold window)."""
import sys, json
doab, outj, bag, items = sys.argv[1:5]; items = items.split(","); rest = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, doab)
import numpy as np
REC = {}
def detail(self, item):
    import doab_eval as de
    bagp = np.asarray(self._bag_points_now, float)
    n, r = self._bag_axis(bag, self.deformable_of(bag), bagp)
    lo, hi, how = self.box(bag)
    P = np.asarray(self.link_origins(item), float)
    out = []
    cen = bagp.mean(axis=0)
    for k, x in enumerate(P):
        rel = bagp - x; al = rel @ n; lat = np.linalg.norm(rel - np.outer(al, n), axis=1)
        m = lat <= r
        inbox = bool(np.all((x >= lo - de.ORIGIN_TOL_M) & (x <= hi + de.ORIGIN_TOL_M)))
        pos, neg = al[m & (al > 0)], al[m & (al < 0)]
        # nearest film point laterally on each side (any radius)
        lp = float(lat[al > 0].min()) if (al > 0).any() else None
        ln = float(lat[al < 0].min()) if (al < 0).any() else None
        out.append({"link": k, "xyz": np.round(x, 4).tolist(), "in_box": inbox,
                    "box_margin_m": np.round(np.minimum(x - lo, hi - x), 4).tolist(),
                    "n_film_pos": int(len(pos)), "n_film_neg": int(len(neg)),
                    "nearest_above_m": round(float(pos.min()), 4) if len(pos) else None,
                    "nearest_below_m": round(float(-neg.max()), 4) if len(neg) else None,
                    "min_lateral_above_m": None if lp is None else round(lp, 4),
                    "min_lateral_below_m": None if ln is None else round(ln, 4),
                    "along_normal_from_bag_centroid_m": round(float((x - cen) @ n), 4),
                    "pass": inbox and len(pos) > 0 and len(neg) > 0})
    return {"normal": np.round(n, 4).tolist(), "r_ray": round(float(r), 4), "box_lo": np.round(lo, 4).tolist(),
            "box_hi": np.round(hi, 4).tolist(), "box": how, "n_film_points": len(bagp),
            "film_along_range_m": [round(float(((bagp - cen) @ n).min()), 4), round(float(((bagp - cen) @ n).max()), 4)],
            "links": out}
def _value(self, m, args):
    r = ORIG[0](self, m, args)
    try:
        if m == "containment" and args.get("b") == bag and args.get("a") in items:
            d = detail(self, args["a"]); d["value"] = r[0] if isinstance(r, tuple) else r
            REC.setdefault(args["a"], []).append(d)
            REC[args["a"]] = REC[args["a"]][-1:]  # keep last
            REC.setdefault("_bagpts", {})
            json.dump(REC, open(outj, "w"), default=str, indent=1)
    except Exception as e:
        print("LPDBG_ERR", repr(e), flush=True)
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
L1.main(rest)
