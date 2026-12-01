# fixer1q: cfg-gated "wind" (goal-construction tooling, coordinator approval 2026-11-13 for 019fdbd0):
# cfg "wind": {band: {"around": card, "waist_half_width_m": .012, "strand_half_gap_m": .0034, "uturn_gap_m": .011, "waist_offset_m": 0.0}}
# the band (a closed rod chain of N rigid segments) is laid as a doubled loop (two parallel strands joined by two U-turns) wound
# once around the card's waist (a stadium round the waist cross-section, in the card's PCA frame), segment centres spaced by the
# band's own centre spacing (chords equal: no stretch), each segment turned so its rod axis follows the path. Done after the goal
# is applied and before any item geometry is read; the per-segment poses are written into the goal after the packer's moves.
import sys
p=sys.argv[1]; s=open(p).read()
a1="    pre._local_pts = {}  # no collider points cached from the start poses\n"
assert s.count(a1)==1
w1='''    _wind_links = {}
    for wb, wc in (cfg.get("wind") or {}).items():
        from scipy.spatial.transform import Rotation as _Rw
        links_, _fr = item_bodies(wb)
        Pq = [pre.usd_pose(b_) for b_ in links_]; Pc = np.array([x[0] for x in Pq]); N_ = len(links_)
        if N_ < 8:
            raise RuntimeError(f"wind {wb}: {N_} links, not a band")
        d_ = float(np.mean(np.linalg.norm(np.roll(Pc, -1, 0) - Pc, axis=1)))  # closed loop: centre spacing
        # each link's rod axis and outward direction in its own frame (from the start ring)
        cc = Pc.mean(0); loc_t, loc_o = [], []
        for i_ in range(N_):
            t_ = Pc[(i_ + 1) % N_] - Pc[i_ - 1]; t_ /= np.linalg.norm(t_)
            o_ = Pc[i_] - cc; o_ -= t_ * (o_ @ t_); o_ /= np.linalg.norm(o_)
            Ri = de.qmat(Pq[i_][1]); loc_t.append(Ri.T @ t_); loc_o.append(Ri.T @ o_)
        lt, lo = np.mean(loc_t, 0), np.mean(loc_o, 0); lt /= np.linalg.norm(lt); lo -= lt * (lo @ lt); lo /= np.linalg.norm(lo)
        # the card frame: PCA of its goal-pose points; bbox centre
        Cp = pre.points(wc["around"], full=True); m_ = Cp.mean(0); _, _, Vt_ = np.linalg.svd(Cp - m_)
        ey, ex, ez = Vt_[0], Vt_[1], Vt_[2]  # length, width, normal
        lc = (Cp - m_) @ np.stack([ex, ey, ez], 1); o_c = m_ + ((lc.max(0) + lc.min(0)) / 2) @ np.stack([ex, ey, ez])
        o_c = o_c + float(wc.get("waist_offset_m", 0.0)) * ey
        hw, ys, dl = float(wc.get("waist_half_width_m", .012)), float(wc.get("strand_half_gap_m", .0034)), float(wc.get("uturn_gap_m", .011))
        def path(r, n=4000):
            # stadium in (x, z) round the waist, arc length from the top-centre, going +x; strands A (y=+ys) / B (y=-ys)
            P_ = 4 * hw + 2 * math.pi * r
            def st(sv):
                sv = sv % P_
                if sv < hw: return np.array([sv, r])
                sv -= hw
                if sv < math.pi * r: a_ = sv / r; return np.array([hw + r * math.sin(a_), r * math.cos(a_)])
                sv -= math.pi * r
                if sv < 2 * hw: return np.array([hw - sv, -r])
                sv -= 2 * hw
                if sv < math.pi * r: a_ = sv / r; return np.array([-hw - r * math.sin(a_), -r * math.cos(a_)])
                sv -= math.pi * r; return np.array([-hw + sv, r])
            L_s = P_ - dl; pts = []
            for sv in np.linspace(dl / 2, dl / 2 + L_s, n):  # A: +x from x=+dl/2 round to x=-dl/2 (arriving +x)
                xz = st(sv); pts.append([xz[0], ys, xz[1]])
            for a_ in np.linspace(math.pi / 2, -math.pi / 2, n // 20)[1:-1]:  # U-turn at x=-dl/2 bulging +x
                pts.append([-dl / 2 + ys * math.cos(a_) * 0 + ys * math.cos(a_), ys * math.sin(a_), r])
            for sv in np.linspace(dl / 2 + L_s, dl / 2, n):  # B: back the other way
                xz = st(sv); pts.append([xz[0], -ys, xz[1]])
            for a_ in np.linspace(-math.pi / 2, math.pi / 2, n // 20)[1:-1]:  # U-turn at x=+dl/2 bulging -x
                pts.append([dl / 2 - ys * math.cos(a_), ys * math.sin(a_), r])
            return np.array(pts)
        def chords(r):
            Q = path(r); k_ = 0; out_ = [Q[0]]
            for _ in range(N_ - 1):
                j_ = k_ + 1
                while j_ < len(Q) and np.linalg.norm(Q[j_] - out_[-1]) < d_: j_ += 1
                if j_ >= len(Q): return None, np.array(out_)
                out_.append(Q[j_]); k_ = j_
            return float(np.linalg.norm(out_[-1] - out_[0])), np.array(out_)
        lo_r, hi_r = 0.0031, 0.03
        for _ in range(40):
            mr = (lo_r + hi_r) / 2; cl, _q = chords(mr)
            if cl is None or cl < d_: lo_r = mr  # path too short for the band (ran out / gap under one spacing): grow
            else: hi_r = mr
        cl, Ql = chords(mr)
        if cl is None or abs(cl - d_) > 0.15 * d_:
            raise RuntimeError(f"wind {wb}: no closing radius (r {mr:.4f}, last chord {cl}, spacing {d_:.4f})")
        rmin = 0.0028 + 0.0003
        Bw = np.stack([ex, ey, ez], 1)
        Wc = o_c + Ql @ Bw.T
        poses_ = {}
        for i_, b_ in enumerate(links_):
            t_ = Wc[(i_ + 1) % N_] - Wc[i_ - 1]; t_ /= np.linalg.norm(t_)
            q_ = Ql[i_]; ow = np.array([q_[0], 0.0, q_[2]]); ow = Bw @ ow
            ow -= t_ * (ow @ t_); ow = ow / max(np.linalg.norm(ow), 1e-9)
            # R maps (lt, lo, lt x lo) -> (t, ow, t x ow)
            A_ = np.stack([lt, lo, np.cross(lt, lo)], 1); B_ = np.stack([t_, ow, np.cross(t_, ow)], 1)
            R_ = B_ @ A_.T; qx = _Rw.from_matrix(R_).as_quat()
            L1.set_world_pose(stage, b_, Wc[i_], qx); poses_[b_] = (Wc[i_], qx)
        _wind_links[wb] = links_
        res.setdefault("wind", {})[wb] = {"around": wc["around"], "links": N_, "centre_spacing_m": round(d_, 5), "stadium_r_m": round(mr, 5),
            "closing_chord_m": round(cl, 5), "cord_to_card_gap_m": round(mr - rmin, 5), "waist_half_width_m": hw,
            "strand_half_gap_m": ys, "uturn_gap_m": dl, "max_chord_err_m": round(float(np.max(np.abs(np.linalg.norm(np.roll(Wc, -1, 0) - Wc, axis=1) - d_))), 6)}
        if mr - rmin < 0:
            raise RuntimeError(f"wind {wb}: stadium radius {mr:.4f} puts the cord into the card")
        dump()
'''+a1
s=s.replace(a1,w1)
a2="    sim.detach_stage()\n    cache.Erase(stage)\n"
assert s.count(a2)==1
s=s.replace(a2,'''    _wind_final = {b_: pre.usd_pose(b_) for wl in _wind_links.values() for b_ in wl}
'''+a2)
a3='    g_out = dict(goal0)\n'
assert s.count(a3)==1
s=s.replace(a3,a3+'''    if _wind_final:  # fixer1q wind: each segment's final pose after the item's own goal pose (apply_goal applies them in order)
        g_out["poses"] = {k: v for k, v in g_out["poses"].items() if k not in _wind_final}
        for b_, (pp_, qq_) in _wind_final.items():
            g_out["poses"][b_] = [*map(float, pp_), *map(float, qq_)]
''')
open(p,"w").write(s); print("patched")
