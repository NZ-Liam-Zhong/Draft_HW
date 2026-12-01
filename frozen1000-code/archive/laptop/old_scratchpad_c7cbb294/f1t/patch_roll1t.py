import sys
src, dst = sys.argv[1], sys.argv[2]
s = open(src).read()

# 1) grid: block against the bag's closed end (mouth = the rest mesh's open boundary)
old = '            uc, vc = (ulo + uhi) / 2 + float(grid.get("du", 0)), (vlo + vhi) / 2 + float(grid.get("dv", 0))\n'
new = old + '''            if grid.get("closed_end_margin_m") is not None:
                # fixer1t: the block sits against the closed end, margin_m from the interior edge (the mouth end is left
                # empty for fold_after_pack mode mouth_roll); the mouth is the rest mesh's open boundary (edges of one triangle)
                _trg = np.asarray(prim.GetAttribute("omniphysics:restTriVtxIndices").Get()).reshape(-1, 3)
                _eg = np.sort(np.r_[_trg[:, [0, 1]], _trg[:, [1, 2]], _trg[:, [2, 0]]], 1)
                _ue, _ce = np.unique(_eg, axis=0, return_counts=True)
                _bv = np.unique(_ue[_ce == 1].ravel())
                if not len(_bv):
                    raise RuntimeError(f"{bag}: grid closed_end_margin_m but the bag mesh has no open boundary (mouth)")
                _um = float(Fl[_bv, 0].mean())
                _mg = float(grid["closed_end_margin_m"])
                uc = (ulo + _mg + W_ / 2) if _um > (ulo + uhi) / 2 else (uhi - _mg - W_ / 2)
                res.setdefault("layout", {}).setdefault(bag, {})["closed_end"] = {"mouth_u_m": round(_um, 4), "block_centre_u_m": round(uc, 4)}
'''
assert s.count(old) == 1; s = s.replace(old, new)

# 2) fold_after_pack mode mouth_roll
old = '''        for fb, fc in cfg["fold_after_pack"].items():
            S = np.asarray(pre.deform_ref[dps[fb]], float); Wb = np.asarray(W[fb], float).copy()
'''
new = '''        for fb, fc in cfg["fold_after_pack"].items():
            S = np.asarray(pre.deform_ref[dps[fb]], float); Wb = np.asarray(W[fb], float).copy()
            if fc.get("mode") == "mouth_roll":
                folded[fb] = _mouth_roll(fb, fc, S, Wb)
                continue
'''
assert s.count(old) == 1; s = s.replace(old, new)

old = '''    if cfg.get("fold_after_pack"):
        from scipy.spatial import cKDTree as _KD
'''
new = '''    def _mouth_roll(fb, fc, S, Wb):
        # fixer1t (coordinator ruling 2026-11-13, 5c4a7756 "roll both bags closed"): goal-construction tooling. The packed,
        # draped bag's empty mouth end is rolled toward its contents: an Archimedean spiral (inner radius r0, turn pitch)
        # sitting on the table just past the filled part, the mouth lip innermost. The down (table-side) layer keeps its rest
        # arc length along the bag (isometric), the up layer lies layer_gap inside it (compressed, never stretched); widths
        # (across the bag) follow the draped hinge line. Rest shape untouched; then the bag settles with everything else.
        from scipy.spatial import cKDTree as _KD2
        _pr = stage.GetPrimAtPath(dps[fb])
        _trg = np.asarray(_pr.GetAttribute("omniphysics:restTriVtxIndices").Get()).reshape(-1, 3)
        _eg = np.sort(np.r_[_trg[:, [0, 1]], _trg[:, [1, 2]], _trg[:, [2, 0]]], 1)
        _ue, _ce = np.unique(_eg, axis=0, return_counts=True)
        lip = np.unique(_ue[_ce == 1].ravel())
        if not len(lip):
            raise RuntimeError(f"mouth_roll {fb}: no open boundary (mouth) in the rest mesh")
        c_ = S.mean(0); _, _, Vt = np.linalg.svd(S - c_)
        U, V, Hh = (S - c_) @ Vt[0], (S - c_) @ Vt[1], (S - c_) @ Vt[2]
        if U[lip].mean() > U.mean():
            U = -U
        Umin = float(U.min())
        hmax = float(np.abs(Hh).max())
        upL, dnL = Hh > 0.5 * hmax, Hh < -0.5 * hmax  # the two film layers (seams / lips between them)
        # filled part: top-bottom separation of the draped layers per rest column
        kd = _KD2(np.c_[U[dnL], V[dnL]]); _, j_ = kd.query(np.c_[U[upL], V[upL]])
        sep = np.linalg.norm(Wb[np.where(upL)[0]] - Wb[np.where(dnL)[0][j_]], axis=1)
        filled = sep > float(fc.get("fill_thresh_m", 0.003))
        if not filled.any():
            raise RuntimeError(f"mouth_roll {fb}: no filled part found (layer separation <= fill_thresh_m)")
        u_fill = float(U[upL][filled].min())
        u_f = u_fill - float(fc.get("margin_m", 0.006))
        L = u_f - Umin
        if L <= 0.01:
            raise RuntimeError(f"mouth_roll {fb}: empty mouth length {L:.4f} m, nothing to roll")
        ro_ = float(_pr.GetAttribute("physxCollision:restOffset").Get() or 0.0005)
        lg = float(fc.get("layer_gap_m") or (2 * ro_ + 0.0003))
        p_ = float(fc.get("pitch_m") or (2 * lg + 0.0003))
        r0, gap_ = float(fc.get("r0_m", 0.006)), float(fc.get("gap_m", 0.002))
        if r0 <= lg:
            raise RuntimeError(f"mouth_roll {fb}: r0 {r0} <= layer gap {lg}")
        b_ = p_ / (2 * math.pi)
        def _arc(Th, n=20001):
            th = np.linspace(0.0, Th, n); r_ = r0 + b_ * th
            seg = np.sqrt(np.diff(r_) ** 2 + (0.5 * (r_[1:] + r_[:-1]) * np.diff(th)) ** 2)
            return th, np.r_[0.0, np.cumsum(seg)]
        lo_, hi_ = 0.0, 400.0
        for _ in range(80):
            m_ = 0.5 * (lo_ + hi_); _, a_ = _arc(m_)
            lo_, hi_ = (m_, hi_) if (gap_ + r0 + b_ * m_ + a_[-1]) < L else (lo_, m_)
        Th = 0.5 * (lo_ + hi_); thv, arc = _arc(Th); R = r0 + b_ * Th; flat = gap_ + R
        # world frame: hinge line = the down layer's column nearest u_f, t_u = toward the mouth (horizontal), z up
        dn_i = np.where(dnL)[0]
        cols = np.unique(np.round(U[dn_i], 4))
        uc_ = cols[np.argmin(np.abs(cols - u_f))]
        hcol = dn_i[np.abs(U[dn_i] - uc_) < 1e-3]
        hcol = hcol[np.argsort(V[hcol])]
        far = dn_i[(U[dn_i] < uc_ - 0.008) & (U[dn_i] > uc_ - 0.025)]
        if len(hcol) < 3 or not len(far):
            raise RuntimeError(f"mouth_roll {fb}: hinge column not found (u_f {u_f:.4f})")
        tu = Wb[far].mean(0) - Wb[hcol].mean(0); tu[2] = 0.0; tu /= np.linalg.norm(tu)
        ez = np.array([0.0, 0.0, 1.0])
        roll = np.where(U < uc_ - 1e-4)[0]
        Wn = Wb.copy()
        for k in roll:
            sk = uc_ - U[k]
            if sk <= flat:
                x, y, nin = sk, 0.0, np.array([0.0, 1.0])
            else:
                so = arc[-1] - (sk - flat)  # arc length from the inner end
                th = float(np.interp(max(so, 0.0), arc, thv)); r_ = r0 + b_ * th
                al = -math.pi / 2 + (Th - th)
                x, y = flat + r_ * math.cos(al), R + r_ * math.sin(al)
                nin = -np.array([math.cos(al), math.sin(al)])
            off = 0.0 if dnL[k] else (lg if upL[k] else 0.5 * lg)
            x, y = x + off * nin[0], y + off * nin[1]
            Hk = np.array([np.interp(V[k], V[hcol], Wb[hcol, d]) for d in range(3)])
            Wn[k] = Hk + x * tu + y * ez
        E_ = np.unique(_eg, axis=0)
        lr_ = np.linalg.norm(S[E_[:, 0]] - S[E_[:, 1]], axis=1)
        ln_ = np.linalg.norm(Wn[E_[:, 0]] - Wn[E_[:, 1]], axis=1)
        inr = np.isin(E_[:, 0], roll) & np.isin(E_[:, 1], roll)
        st_in = float((ln_[inr] / np.maximum(lr_[inr], 1e-9)).max())
        st_all = float((ln_ / np.maximum(lr_, 1e-9)).max())
        if st_in > 1.0 + float(fc.get("max_stretch", 0.01)):
            raise RuntimeError(f"mouth_roll {fb}: roll stretches an edge {st_in:.4f} x rest")
        res.setdefault("fold_after_pack", {})[fb] = {"mode": "mouth_roll", "lip_vertices": int(len(lip)), "u_fill_rest_m": round(u_fill, 4),
            "u_hinge_rest_m": round(float(uc_), 4), "rolled_length_m": round(float(L), 4), "turns": round(Th / (2 * math.pi), 3),
            "outer_radius_m": round(R, 4), "r0_m": r0, "pitch_m": round(p_, 5), "layer_gap_m": round(lg, 5), "gap_m": gap_,
            "edge_ratio_max_roll": round(st_in, 4), "edge_ratio_max_all": round(st_all, 4), "toward_mouth_world": np.round(tu, 4).tolist(),
            "lip_points": lip.tolist()}
        return Wn

    if cfg.get("fold_after_pack"):
        from scipy.spatial import cKDTree as _KD
'''
assert s.count(old) == 1; s = s.replace(old, new)

old = '''        for fb, fc in cfg["fold_after_pack"].items():
            tp = np.asarray(fc["tip_points"], int); res["fold_after_pack"][fb]["tip_drop_after_settle_m"] = round(float('''
new = '''        for fb, fc in cfg["fold_after_pack"].items():
            if fc.get("mode") == "mouth_roll":
                lp_ = np.asarray(res["fold_after_pack"][fb]["lip_points"], int)
                res["fold_after_pack"][fb]["lip_drop_after_settle_m"] = round(float(np.linalg.norm(W[fb][lp_].mean(0) - folded[fb][lp_].mean(0))), 4)
                continue
            tp = np.asarray(fc["tip_points"], int); res["fold_after_pack"][fb]["tip_drop_after_settle_m"] = round(float('''
assert s.count(old) == 1; s = s.replace(old, new)
open(dst, "w").write(s)
