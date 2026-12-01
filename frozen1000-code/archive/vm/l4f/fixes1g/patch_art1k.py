p="isaac_pack_new.py"; s=open(p).read()
a="""    gl = L1.apply_goal(stage, manifest, goal0, pre)
"""
b="""    _pre_pose = {b_: pre.usd_pose(b_) for b_ in pre.rigid}  # fixer1k: start poses, for the articulated-link fix below
    gl = L1.apply_goal(stage, manifest, goal0, pre)
"""
c="""    film_off, top_idx, seam_gap = {}, {}, {}
"""
d="""    # fixer1k: an articulated item whose goal pose names one link (2dc16d71 case_1 -> .../Asset/Base): apply_goal moves
    # that link only; PhysX carries the other links with it (reduced coordinates), but in USD they stay at their START
    # poses, and the packer reads item geometry from USD. Move every link apply_goal left at its start rigidly with the
    # frame link's goal delta (same rule as apply_goal's multi-body branch), before any item geometry is read.
    res["articulated_links_moved"] = {}
    for it in sorted({i for v in bag_items.values() for i in v} | set((goal0.get("poses") or {}))):
        if it not in (goal0.get("poses") or {}) or _is_deform(it):
            continue
        try:
            bodies_, frame_ = item_bodies(it)
        except de.Unmeasurable:
            continue
        if len(bodies_) < 2 or art_root(frame_) is None or frame_ not in _pre_pose:
            continue
        delta_ = de.pose_mul(pre.usd_pose(frame_), de.pose_inv(*_pre_pose[frame_]))
        moved_ = []
        for b_ in bodies_:
            if b_ == frame_ or b_ not in _pre_pose:
                continue
            cp_, cq_ = pre.usd_pose(b_)
            if np.allclose(cp_, _pre_pose[b_][0], atol=1e-6) and abs(abs(float(cq_ @ _pre_pose[b_][1])) - 1.0) < 1e-7:
                pp_, qq_ = de.pose_mul(delta_, _pre_pose[b_])
                L1.set_world_pose(stage, b_, pp_, qq_)
                moved_.append(b_)
        if moved_:
            res["articulated_links_moved"][it] = moved_
    pre._local_pts = {}  # no collider points cached from the start poses
    film_off, top_idx, seam_gap = {}, {}, {}
"""
assert s.count(a)==1 and s.count(c)==1
open(p,"w").write(s.replace(a,b).replace(c,d)); print("patched")
