"""fixer1ai: isaac_pack_new.py 73a3fc43 -> isaac_pack_1ai.py: reshape mode "fold" for VOLUMETRIC soft bodies (TetMesh).
Goal-construction tooling (coordinator approval 2026-11-14, GX011128), same category as fixer1p's roll mode. Off unless the
cfg reshape names an item with mode "fold". Usage: python3 patch_fold1ai.py SRC DST"""
import sys

src, dst = sys.argv[1:3]
s = open(src).read()


def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"anchor found {n} times: {old[:80]!r}")
    s = s.replace(old, new)


FOLD = r'''
    def _fold_volume(_it, _rs):
        # fixer1ai (coordinator approval 2026-11-14, GX011128 "fold the two wrist weights", goal-construction tooling like
        # fixer1p's roll): a VOLUMETRIC soft body (TetMesh, one connected tet mesh) is folded in half about a width-axis
        # hinge. Points only: the rest shape, material and mesh are untouched; no mechanism. In the rest frame (axis_rest =
        # length, up_rest = thickness), B = the part within hinge_from_min_end_m[0] of the min end goes over the up face
        # (over "top") or under the bottom face ("bottom") as the rigid 180-degree turn x' = 2*xm - x, z' = 2*zc - z (zc = face
        # +- gap_m / 2), A = the part beyond hinge_from_min_end_m[1] stays; the hinge nodes in between take the shape of
        # least strain (sum over tets of (|Green strain|^2 + 2 log^2 J)^2, J > 0 barrier), reached by continuation (B
        # turned in `steps` increments, every step re-minimised from the last valid shape). Then checked: every tet J > 0,
        # edge length ratio and tet volume ratio (J) inside the cfg tolerances, total volume within vol_tol, no vertex
        # inside another tet, no boundary edge through a boundary triangle, folded layers >= gap_m * 0.9 apart.
        from scipy.optimize import minimize as _min
        _prim = stage.GetPrimAtPath(pre.deformable_of(_it))
        _ta = _prim.GetAttribute("omniphysics:restTetVtxIndices")
        _T = np.asarray((_ta.Get() if _ta and _ta.Get() is not None else _prim.GetAttribute("tetVertexIndices").Get()), int).reshape(-1, 4)
        _Rl = np.asarray(_prim.GetAttribute("omniphysics:restShapePoints").Get(), float)
        _P = pre.deform_points(pre.deformable_of(_it))
        if len(_Rl) != len(_P) or _T.max() >= len(_Rl):
            raise RuntimeError(f"reshape {_it}: fold needs a TetMesh whose rest points match its points")
        _u = np.asarray(_rs.get("axis_rest", [1.0, 0.0, 0.0]), float); _u /= np.linalg.norm(_u)
        _w = np.asarray(_rs.get("up_rest", [0.0, 0.0, 1.0]), float); _w = _w - (_w @ _u) * _u; _w /= np.linalg.norm(_w)
        _v = np.cross(_w, _u)
        _c = _Rl.mean(0)
        _Q = np.stack([(_Rl - _c) @ _u, (_Rl - _c) @ _v, (_Rl - _c) @ _w], 1)  # (x along, y across, z up), rest frame
        _x0 = float(_Q[:, 0].min())
        _bl, _al = (_x0 + float(h) for h in _rs["hinge_from_min_end_m"])
        _xm = _x0 + float(_rs["mirror_from_min_end_m"])
        _g = float(_rs.get("gap_m", 0.002))
        _over = _rs.get("over", "top")
        _zc = (float(_Q[:, 2].max()) + _g / 2) if _over == "top" else (float(_Q[:, 2].min()) - _g / 2)
        _B, _A = _Q[:, 0] <= _bl, _Q[:, 0] >= _al
        _free = np.where(~(_A | _B))[0]
        if not len(_free) or not _B.any() or not _A.any():
            raise RuntimeError(f"reshape {_it}: fold hinge {_rs['hinge_from_min_end_m']} leaves no hinge / no B / no A")
        _Dm = np.stack([_Q[_T[:, k]] - _Q[_T[:, 0]] for k in (1, 2, 3)], 2)
        _DmI = np.linalg.inv(_Dm)

        def _F(X):
            return np.stack([X[_T[:, k]] - X[_T[:, 0]] for k in (1, 2, 3)], 2) @ _DmI

        def _eg(X, k=2.0, j0=0.3, kb=1e3):
            F = _F(X)
            f0, f1, f2 = F[:, :, 0], F[:, :, 1], F[:, :, 2]
            cof = np.stack([np.cross(f1, f2), np.cross(f2, f0), np.cross(f0, f1)], 2)
            J = (f0 * cof[:, :, 0]).sum(1)
            E = 0.5 * (np.transpose(F, (0, 2, 1)) @ F - np.eye(3))
            Jc = np.maximum(J, j0); lJ = np.log(Jc); lo = J < j0
            psi = (E ** 2).sum((1, 2)) + k * lJ ** 2 + kb * np.where(lo, (j0 - J) ** 2, 0.0)
            Pk = 2.0 * F @ E + np.where(lo, -2 * kb * (j0 - J), 2 * k * lJ / Jc)[:, None, None] * cof
            Pk = (2.0 * psi)[:, None, None] * Pk
            H = Pk @ np.transpose(_DmI, (0, 2, 1))
            G = np.zeros_like(X)
            for c_ in range(3):
                np.add.at(G, _T[:, c_ + 1], H[:, :, c_])
                np.add.at(G, _T[:, 0], -H[:, :, c_])
            return float((psi ** 2).sum()), G

        _tip = _Q[_B][np.argmin(_Q[_B, 0])]
        _sg = 1.0 if (_zc + (_tip[0] - _xm) * (-math.sin(0.1)) + (_tip[2] - _zc) * math.cos(0.1)) > _tip[2] else -1.0
        if _over != "top":
            _sg = -_sg
        X = _Q.copy()
        _planar = bool(_rs.get("planar", False))
        _steps = int(_rs.get("steps", 36))
        _wf = np.clip((_al - _Q[_free, 0]) / (_al - _bl), 0, 1)
        for st in range(1, _steps + 1):
            th = _sg * math.pi * st / _steps
            cs, sn = math.cos(th), math.sin(th)
            Xn = X.copy()
            dx, dz = _Q[_B, 0] - _xm, _Q[_B, 2] - _zc
            Xn[_B, 0], Xn[_B, 2] = _xm + cs * dx + sn * dz, _zc - sn * dx + cs * dz

            def fg(z_, Xb=Xn):
                Y = Xb.copy(); Y[_free] = z_.reshape(-1, 3)
                e_, G_ = _eg(Y)
                if _planar:  # the fold stays in the length-thickness plane (no sideways bulge)
                    G_[:, 1] = 0.0
                return e_, G_[_free].ravel()
            tw = th * _wf
            v1 = X[_free].copy()
            ddx, ddz = X[_free, 0] - _xm, X[_free, 2] - _zc
            v1[:, 0], v1[:, 2] = _xm + np.cos(tw) * ddx + np.sin(tw) * ddz, _zc - np.sin(tw) * ddx + np.cos(tw) * ddz
            v0 = min((X[_free].copy(), v1), key=lambda vv: fg(vv.ravel())[0])
            r_ = _min(fg, v0.ravel(), jac=True, method="L-BFGS-B", options={"maxiter": 400, "maxcor": 30, "gtol": 1e-9, "ftol": 1e-12})
            Xn[_free] = r_.x.reshape(-1, 3)
            X = Xn
        r_ = _min(fg, X[_free].ravel(), jac=True, method="L-BFGS-B", options={"maxiter": 5000, "maxcor": 30, "gtol": 1e-9, "ftol": 1e-12})
        X[_free] = r_.x.reshape(-1, 3)
        # checks
        J = np.linalg.det(_F(X))
        _Ed = np.unique(np.sort(np.concatenate([_T[:, [i, j]] for i in range(4) for j in range(i + 1, 4)]), 1), axis=0)
        _er = np.linalg.norm(X[_Ed[:, 0]] - X[_Ed[:, 1]], axis=1) / np.linalg.norm(_Q[_Ed[:, 0]] - _Q[_Ed[:, 1]], axis=1)
        _vr = float(np.linalg.det(np.stack([X[_T[:, k]] - X[_T[:, 0]] for k in (1, 2, 3)], 2)).sum() / np.linalg.det(_Dm).sum())
        _fc = np.sort(np.concatenate([_T[:, [0, 1, 2]], _T[:, [0, 1, 3]], _T[:, [0, 2, 3]], _T[:, [1, 2, 3]]]), 1)
        _uf, _cf = np.unique(_fc, axis=0, return_counts=True)
        _BF = _uf[_cf == 1]
        _BE = np.unique(np.sort(np.concatenate([_BF[:, [0, 1]], _BF[:, [1, 2]], _BF[:, [0, 2]]]), 1), axis=0)
        _hits = 0
        P0_, d_ = X[_BE[:, 0]], X[_BE[:, 1]] - X[_BE[:, 0]]
        for f_ in _BF:
            a_, e1, e2 = X[f_[0]], X[f_[1]] - X[f_[0]], X[f_[2]] - X[f_[0]]
            h_ = np.cross(d_, e2); det_ = h_ @ e1; ok_ = np.abs(det_) > 1e-12
            iv = np.where(ok_, 1.0 / np.where(ok_, det_, 1.0), 0.0)
            s_ = P0_ - a_; uu = iv * (s_ * h_).sum(1); q_ = np.cross(s_, e1); vv = iv * (d_ * q_).sum(1); tt = iv * (q_ @ e2)
            sh = (_BE[:, :, None] == f_[None, None, :]).any((1, 2))
            _hits += int((ok_ & ~sh & (uu > 1e-6) & (vv > 1e-6) & (uu + vv < 1 - 1e-6) & (tt > 1e-6) & (tt < 1 - 1e-6)).sum())
        _DI = np.linalg.inv(np.stack([X[_T[:, k]] - X[_T[:, 0]] for k in (1, 2, 3)], 2))
        _inside = 0
        for vi in range(len(X)):
            bb = np.einsum("mij,mj->mi", _DI, X[vi] - X[_T[:, 0]])
            _inside += int((((np.c_[1 - bb.sum(1), bb]) > 1e-7).all(1) & ~(_T == vi).any(1)).any())
        _bv = np.unique(_BF)
        _Dx = np.linalg.norm(X[_bv][:, None] - X[_bv][None], axis=2)
        _Dr = np.linalg.norm(_Q[_bv][:, None] - _Q[_bv][None], axis=2)
        _layer_gap = float(np.where(_Dr > float(_rs.get("layer_ring_m", 0.02)), _Dx, np.inf).min())
        _el, _eh = map(float, _rs.get("edge_ratio_range", [0.5, 1.5]))
        _jl, _jh = map(float, _rs.get("tet_J_range", [0.6, 1.4]))
        _vt = float(_rs.get("vol_tol", 0.05))
        rep_ = {"mode": "fold", "over": _over, "hinge_from_min_end_m": _rs["hinge_from_min_end_m"], "mirror_from_min_end_m": _rs["mirror_from_min_end_m"],
                "gap_m": _g, "planar": _planar, "hinge_nodes": int(len(_free)), "b_nodes": int(_B.sum()), "a_nodes": int(_A.sum()), "steps": _steps,
                "edge_ratio_min": round(float(_er.min()), 4), "edge_ratio_max": round(float(_er.max()), 4),
                "edge_ratio_p1_p99": [round(float(np.percentile(_er, 1)), 4), round(float(np.percentile(_er, 99)), 4)],
                "tet_J_min": round(float(J.min()), 4), "tet_J_max": round(float(J.max()), 4), "volume_ratio": round(_vr, 5),
                "self_intersections": _hits, "vertices_inside_other_tets": _inside, "layer_gap_min_m": round(_layer_gap, 5),
                "opt_energy": round(float(r_.fun), 4)}
        bad_ = []
        if not (_el <= _er.min() and _er.max() <= _eh):
            bad_.append(f"edge ratio {_er.min():.3f}..{_er.max():.3f} outside {_el}..{_eh}")
        if not (_jl <= J.min() and J.max() <= _jh):
            bad_.append(f"tet J {J.min():.3f}..{J.max():.3f} outside {_jl}..{_jh}")
        if abs(_vr - 1.0) > _vt:
            bad_.append(f"volume ratio {_vr:.4f} outside 1 +- {_vt}")
        if _hits or _inside:
            bad_.append(f"self-intersection ({_hits} edge/triangle, {_inside} vertices inside tets)")
        if _layer_gap < 0.9 * _g:
            bad_.append(f"folded layers {_layer_gap*1000:.2f} mm apart (< 0.9 x gap)")
        if bad_:
            res.setdefault("reshape", {})[_it] = rep_
            raise RuntimeError(f"reshape {_it}: fold " + "; ".join(bad_))
        # world: the rest frame fitted rigidly onto the item's current points; the folded body's bottom where the item's was
        Xl = _c + X[:, :1] * _u + X[:, 1:2] * _v + X[:, 2:3] * _w
        A_, B_ = _Rl - _Rl.mean(0), _P - _P.mean(0)
        U_, _s, Vt_ = np.linalg.svd(A_.T @ B_)
        D_ = np.diag([1, 1, np.sign(np.linalg.det(Vt_.T @ U_.T))])
        Rw_ = Vt_.T @ D_ @ U_.T
        N_ = (Xl - _Rl.mean(0)) @ Rw_.T + _P.mean(0)
        N_[:, 2] += float(_P[:, 2].min()) - float(N_[:, 2].min())
        rep_["extent_m"] = np.round(np.ptp(N_, axis=0), 4).tolist()
        return N_, rep_

'''

# 1) the fold helper, defined just before the reshape loop
rep("""    reshaped = {}
    if cfg.get("reshape") and a.start:""", FOLD.lstrip("\n") + """    reshaped = {}
    if cfg.get("reshape") and a.start:""")

# 2) the mode switch: fold handled by the helper, roll unchanged
rep("""    for _it, _rs in (cfg.get("reshape") or {}).items():
        if _rs.get("mode") != "roll":
            raise RuntimeError(f"reshape {_it}: mode {_rs.get('mode')!r} (roll)")
        _dp = pre.deformable_of(_it)""", """    for _it, _rs in (cfg.get("reshape") or {}).items():
        if _rs.get("mode") == "fold":  # fixer1ai: volumetric fold
            if pre.deformable_of(_it) is None:
                raise RuntimeError(f"reshape {_it}: not a deformable")
            _N, _rp = _fold_volume(_it, _rs)
            _lg: dict = {}
            L1.apply_deformable_points(stage, {"deformable_points": {_it: {"points": _N.tolist(), "frame": "world"}}}, pre, _lg)
            if _lg.get("errors"):
                raise RuntimeError(f"reshape {_it}: {_lg['errors']}")
            pre._local_pts = {}
            reshaped[_it] = pre.deformable_of(_it)
            res.setdefault("reshape", {})[_it] = _rp
            dump()
            continue
        if _rs.get("mode") != "roll":
            raise RuntimeError(f"reshape {_it}: mode {_rs.get('mode')!r} (roll | fold)")
        _dp = pre.deformable_of(_it)""")

# 3) the goal source note of a reshaped item (roll text unchanged)
rep("""                                         "source": f"isaac_pack (fixer1p reshape roll, 2026-11-13): {b} rolled isometrically "
                                                   f"(layer gap {res['reshape'][b]['pitch_m']*1000:.1f} mm), packed and draped {a.drape_s} s in Isaac; rest shape unchanged"}""",
    """                                         "source": (f"isaac_pack (fixer1p reshape roll, 2026-11-13): {b} rolled isometrically "
                                                   f"(layer gap {res['reshape'][b]['pitch_m']*1000:.1f} mm), packed and draped {a.drape_s} s in Isaac; rest shape unchanged")
                                         if res['reshape'][b].get('mode', 'roll') == 'roll' else
                                                  (f"isaac_pack (fixer1ai reshape fold, 2026-11-14): {b} folded in half (least-strain hinge, edge ratio "
                                                   f"{res['reshape'][b]['edge_ratio_min']}..{res['reshape'][b]['edge_ratio_max']}, volume x{res['reshape'][b]['volume_ratio']}, "
                                                   f"layer gap {res['reshape'][b]['gap_m']*1000:.1f} mm), packed and draped {a.drape_s} s in Isaac; rest shape unchanged")}""")
open(dst, "w").write(s)
print("wrote", dst)
