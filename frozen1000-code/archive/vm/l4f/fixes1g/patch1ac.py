import sys
src,dst=sys.argv[1],sys.argv[2]
s=open(src).read()
def rep(old,new):
    global s
    assert s.count(old)==1,old[:80]
    s=s.replace(old,new)
rep('''        lg3: dict = {}
        L1.apply_deformable_points(stage, {"deformable_points": {b: {"points": Wb.tolist(), "frame": "world"}
                                                                 for b, Wb in {**W, **WR0}.items()}}, pre, lg3)''',
'''        # fixer1ac (2026-11-14): every OTHER deformable (stock bags under/beside the packed bags) re-attached at its live
        # PhysX shape too (was: only the packed bags' film was written, so at re-attach the stock bags snapped back to their
        # USD start shape and re-relaxed under the released items -- bec580c8 stock bags 38 mm, cases tumbled 13-155 deg)
        _own0 = set(dps.values()) | set(dps_r.values())
        OD0, od_skip = {}, {}
        for body_, pts_ in sorted(live.deformables.items()):
            if pts_ in _own0:
                continue
            nm_ = body_.rstrip("/").split("/")[-1]
            if pre.deformable_of(nm_) != pts_:
                od_skip[nm_] = "name does not resolve to its points prim"
                continue
            OD0[nm_] = live.deform_points(pts_)
        lg3: dict = {}
        L1.apply_deformable_points(stage, {"deformable_points": {b: {"points": Wb.tolist(), "frame": "world"}
                                                                 for b, Wb in {**W, **WR0, **OD0}.items()}}, pre, lg3)''')
rep('''        prev = {b: live.deform_points(p) for b, p in dps.items()}
        t_r, chunk, rtrace = 0.0, max(1, int(round(0.25 * hz))), []''',
'''        prev = {b: live.deform_points(p) for b, p in dps.items()}
        odp = {nm_: pre.deformable_of(nm_) for nm_ in OD0}  # fixer1ac: the other deformables must settle too
        prevO = {nm_: live.deform_points(p_) for nm_, p_ in odp.items()}
        t_r, chunk, rtrace = 0.0, max(1, int(round(0.25 * hz))), []''')
rep('''            rtrace.append({"t": round(t_r, 3), "item_max_speed_mps": round(vi, 4), "film_p95_speed_mps": round(vf, 4)})
            prevI, prev = curI, cur
            r_settled = vi < 0.005 and vf < 0.005''',
'''            curO = {nm_: live.deform_points(p_) for nm_, p_ in odp.items()}
            vo = max([float(np.percentile(np.linalg.norm(curO[k_] - prevO[k_], axis=1), 95)) for k_ in odp] or [0.0]) / el
            rtrace.append({"t": round(t_r, 3), "item_max_speed_mps": round(vi, 4), "film_p95_speed_mps": round(vf, 4),
                           "other_film_p95_speed_mps": round(vo, 4)})
            prevI, prev, prevO = curI, cur, curO
            r_settled = vi < 0.005 and vf < 0.005 and vo < 0.005''')
rep('''        res["release_settle"] = {"other_deformables": other_def,''',
'''        res["release_settle"] = {"other_deformables": other_def, "other_deformables_not_rewritten_at_release": od_skip,''')
open(dst,"w").write(s)
