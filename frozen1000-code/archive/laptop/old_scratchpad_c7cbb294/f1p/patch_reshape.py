import sys,hashlib
src,dst=sys.argv[1:3]; s=open(src).read()
def rep(old,new,cnt=1):
    global s
    assert s.count(old)==cnt,(old[:60],s.count(old)); s=s.replace(old,new)
BLOCK='''    pre._local_pts = {}  # no collider points cached from the start poses
    # fixer1p: cfg "reshape" {item: {"mode": "roll", "grid": [rows, cols], "pitch_m", "r0_m"}} (goal-construction tooling,
    # coordinator ruling 2026-11-13, GX011138: the band is rolled before it is bagged): a deformable strip item (a
    # rows x cols grid sim mesh, row-major, rows along the strip) is ROLLED into an Archimedean spiral about its width
    # axis before the layout. Isometric: every row keeps its rest arc length along the strip (rest row-centroid arc
    # length mapped onto spiral arc length), every column its rest width offset; rest shape untouched (points only).
    # The rolled item is then laid out, tented and draped like any other item (not held), and its DRAPED points are
    # written into the goal's deformable_points. Off unless the cfg names the item.
    reshaped = {}
    if cfg.get("reshape") and a.start:
        raise RuntimeError("reshape is goal-mode tooling only")
    for _it, _rs in (cfg.get("reshape") or {}).items():
        if _rs.get("mode") != "roll":
            raise RuntimeError(f"reshape {_it}: mode {_rs.get('mode')!r} (roll)")
        _dp = pre.deformable_of(_it)
        if _dp is None:
            raise RuntimeError(f"reshape {_it}: not a deformable")
        _prim = stage.GetPrimAtPath(_dp)
        _nr, _nc = map(int, _rs["grid"])
        _rest = np.asarray(_prim.GetAttribute("omniphysics:restShapePoints").Get(), float)
        _P = pre.deform_points(_dp)
        if len(_rest) != _nr * _nc or len(_P) != _nr * _nc:
            raise RuntimeError(f"reshape {_it}: {len(_rest)} rest points != grid {_nr}x{_nc}")
        _G = _rest.reshape(_nr, _nc, 3)
        _wc = np.linalg.norm(np.diff(_G, axis=1), axis=2)  # column steps per row (rest)
        if float(np.ptp(_wc, axis=0).max()) > 1e-4:
            raise RuntimeError(f"reshape {_it}: column steps differ between rows (not a row-major strip grid)")
        _wj = np.r_[0.0, np.cumsum(_wc.mean(0))]
        _wj = _wj - _wj.mean()
        _cen = _G.mean(1)
        _tri = np.asarray(_prim.GetAttribute("omniphysics:restTriVtxIndices").Get()).reshape(-1, 3)
        _E = np.unique(np.sort(np.r_[_tri[:, [0, 1]], _tri[:, [1, 2]], _tri[:, [2, 0]]], 1), axis=0)
        _loop = bool(((_E[:, 0] // _nc == 0) & (_E[:, 1] // _nc == _nr - 1)).any())  # a closed band (row 0 joins the last row)
        _stp = np.linalg.norm(np.diff(np.r_[_cen, _cen[:1]] if _loop else _cen, axis=0), axis=1)
        _si = np.r_[0.0, np.cumsum(_stp)][:_nr]
        _Ls = float(_stp.sum())
        _pitch, _r0 = float(_rs.get("pitch_m", 0.0025)), float(_rs.get("r0_m", 0.006))
        # the path: open strip = one spiral r0 + pitch*th/2pi; loop = flattened double layer (gap d) rolled: inner spiral
        # out to th1, a fold (semicircle, diameter d), the outer layer (r + d) back in, a fold back to the start; the
        # turn pitch is 2*d so the layers of successive turns stay d apart
        _d = _pitch
        _b = (2 * _d if _loop else _d) / (2 * math.pi)

        def _spiral(th, off):
            r_ = _r0 + off + _b * th
            return np.stack([r_ * np.cos(th), r_ * np.sin(th)], 1)

        def _semi(th, r_in, n_=60):  # from radius r_in to r_in + d at angle th, bulging forward (+theta side)
            c_ = (r_in + 0.5 * _d) * np.array([math.cos(th), math.sin(th)])
            rd = np.array([math.cos(th), math.sin(th)]); tg = np.array([-math.sin(th), math.cos(th)])
            ph = np.linspace(math.pi, 0.0, n_)
            return c_[None] + 0.5 * _d * (np.cos(ph)[:, None] * rd[None] + np.sin(ph)[:, None] * tg[None])

        def _path(th1):
            if not _loop:
                return _spiral(np.linspace(0.0, th1, 20001), 0.0)
            ti = np.linspace(0.0, th1, 20001)
            s1 = _semi(th1, _r0 + _b * th1)
            s2 = _semi(0.0, _r0)[::-1] * np.array([1.0, -1.0])  # the start fold bulges backward (-theta side)
            return np.concatenate([_spiral(ti, 0.0), s1[1:], _spiral(ti[::-1], _d)[1:], s2[1:]])

        def _plen(Q):
            return float(np.linalg.norm(np.diff(Q, axis=0), axis=1).sum())

        lo_, hi_ = 0.1, 400.0
        for _ in range(80):
            mid_ = 0.5 * (lo_ + hi_)
            lo_, hi_ = (mid_, hi_) if _plen(_path(mid_)) < _Ls else (lo_, mid_)
        _Q = _path(0.5 * (lo_ + hi_))
        _qa = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(_Q, axis=0), axis=1))]
        # phase: a rest fold (the shortest row step cluster) sits on the outer-end fold of the roll
        _ph = 0.0
        if _loop:
            _fold = int(np.argmin(_stp))
            _s_semi1 = float(_qa[20000] + 0.5 * (_qa[20000 + 59] - _qa[20000]))
            _ph = (_si[_fold] + 0.5 * _stp[_fold]) - _s_semi1
        _sq = np.mod(_si - _ph, _qa[-1])
        _xy = np.stack([np.interp(_sq, _qa, _Q[:, 0]), np.interp(_sq, _qa, _Q[:, 1])], 1)
        _ri = np.linalg.norm(_xy, axis=1)
        _thi = np.arctan2(_xy[:, 1], _xy[:, 0])
        # world frame of the roll: axis = the strip's width direction now (horizontal), centred where the item is
        _PG = _P.reshape(_nr, _nc, 3)
        _ax = (_PG[:, -1] - _PG[:, 0]).mean(0)
        _ax[2] = 0.0
        _ax /= np.linalg.norm(_ax)
        _ea = np.cross(np.array([0.0, 0.0, 1.0]), _ax)
        _ez = np.array([0.0, 0.0, 1.0])
        _Rout = float(_ri.max())
        _ctr = _P.mean(0)
        _ctr[2] = float(_P[:, 2].min()) + _Rout  # the roll's bottom where the item's bottom was
        _rad = _xy[:, :1] * _ea[None] + _xy[:, 1:] * _ez[None]  # (rows, 3)
        _N = (_ctr[None, None] + _rad[:, None, :] + _wj[None, :, None] * _ax[None, None]).reshape(-1, 3)
        _lr = np.linalg.norm(_rest[_E[:, 0]] - _rest[_E[:, 1]], axis=1)
        _ln = np.linalg.norm(_N[_E[:, 0]] - _N[_E[:, 1]], axis=1)
        _st = _ln / np.maximum(_lr, 1e-9)
        if float(_st.max()) > 1.0 + float(_rs.get("max_stretch", 0.005)):
            raise RuntimeError(f"reshape {_it}: roll stretches an edge {float(_st.max()):.4f} x rest")
        # clearance between turns (non-neighbour rows, same column): the pitch less the rows' chord sag
        _rows = _N.reshape(_nr, _nc, 3)[:, _nc // 2]
        _dm = np.linalg.norm(_rows[:, None] - _rows[None], axis=2)
        _ii, _jj = np.meshgrid(np.arange(_nr), np.arange(_nr), indexing="ij")
        _ds = np.abs(_si[:, None] - _si[None])
        _ds = np.minimum(_ds, _Ls - _ds) if _loop else _ds
        _far = _ds > 3 * _d
        _turn_min = float(_dm[_far].min()) if _far.any() else None
        _lg: dict = {}
        L1.apply_deformable_points(stage, {"deformable_points": {_it: {"points": _N.tolist(), "frame": "world"}}}, pre, _lg)
        if _lg.get("errors"):
            raise RuntimeError(f"reshape {_it}: {_lg['errors']}")
        pre._local_pts = {}
        reshaped[_it] = _dp
        res.setdefault("reshape", {})[_it] = {"mode": "roll", "grid": [_nr, _nc], "strip_length_m": round(_Ls, 4),
                                             "width_m": round(float(np.ptp(_wj)), 4), "pitch_m": _pitch, "r0_m": _r0,
                                             "closed_loop": _loop, "turns": round(0.5 * (lo_ + hi_) / (2 * math.pi), 3), "phase_m": round(float(_ph), 4),
                                             "outer_diameter_m": round(2 * _Rout, 4), "axis_world": np.round(_ax, 4).tolist(),
                                             "edge_ratio_max": round(float(_st.max()), 5), "edge_ratio_min": round(float(_st.min()), 5),
                                             "edge_ratio_p95_abs_dev": round(float(np.percentile(np.abs(_st - 1), 95)), 5),
                                             "turn_gap_min_m": None if _turn_min is None else round(_turn_min, 5)}
'''
rep("    pre._local_pts = {}  # no collider points cached from the start poses\n",BLOCK)
rep("    dps = {b: live.deformable_of(b) for b in bag_items}\n",
    "    dps = {b: live.deformable_of(b) for b in bag_items}\n    dps_r = dict(reshaped)  # fixer1p: rolled items (draped free; their draped points go into the goal)\n")
rep('''    W = {b: live.deform_points(p) for b, p in dps.items()}
    # gate''','''    W = {b: live.deform_points(p) for b, p in dps.items()}
    WR = {b: live.deform_points(p) for b, p in dps_r.items()}  # fixer1p
    # gate''')
rep('''    g_out["_isaac_pack"] = {''','''    for b, Wb in WR.items():  # fixer1p: the rolled item's draped shape
        fn = f"{b}_points.npy"
        np.save(out / fn, Wb.astype(np.float64))
        g_out["deformable_points"][b] = {"file": fn, "frame": "world", "n": int(len(Wb)),
                                         "source": f"isaac_pack (fixer1p reshape roll, 2026-11-13): {b} rolled isometrically "
                                                   f"(layer gap {res['reshape'][b]['pitch_m']*1000:.1f} mm), packed and draped {a.drape_s} s in Isaac; rest shape unchanged"}
    g_out["_isaac_pack"] = {''')
# gate: the rolled item's own points must stay finite
rep("    finite = all(np.isfinite(Wb).all() for Wb in W.values())\n",
    "    finite = all(np.isfinite(Wb).all() for Wb in list(W.values()) + list(WR.values()))\n")
open(dst,"w").write(s); print(hashlib.md5(s.encode()).hexdigest()[:8])
