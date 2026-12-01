import sys
s=open(sys.argv[1]).read()
def rep(old,new):
    global s
    assert s.count(old)==1,old[:70]; s=s.replace(old,new)
rep('''            OD0[nm_] = live.deform_points(pts_)
        lg3: dict = {}''','''            OD0[nm_] = live.deform_points(pts_)
        # fixer1ac cfg release_settle.other_deformables: "live" (default: their live shape) | "start": every other deformable
        # re-attached at its EXPORT start shape and left out of the goal, so the release starts where Level 1 starts them
        # (bec580c8: the 12 stock bags are not at rest at export, they puff 38 mm; written puffed under the packed bags the
        # goal blew up in a fresh Level 1)
        _od_mode = str(rcfg.get("other_deformables", "live"))
        if _od_mode not in ("live", "start"):
            raise RuntimeError(f"release_settle.other_deformables {_od_mode!r} (live | start)")
        if _od_mode == "start":
            OD0 = {nm_: np.asarray(pre.deform_ref[pre.deformable_of(nm_)], float) for nm_ in OD0}
        lg3: dict = {}''')
rep('''            if dmax_ is None or dmax_ > 0.0005:
                WO[nm_] = Pn_''','''            if (dmax_ is None or dmax_ > 0.0005) and _od_mode == "live":
                WO[nm_] = Pn_''')
rep('''"strip_poses_written_to_goal": len(_strips_w),''','''"strip_poses_written_to_goal": len(_strips_w), "other_deformables_mode": _od_mode,''')
open(sys.argv[2],"w").write(s)
