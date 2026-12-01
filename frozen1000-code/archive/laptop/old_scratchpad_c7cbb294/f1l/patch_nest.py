import sys
p=sys.argv[1]; s=open(p).read()
def rep(old,new,cnt=1):
    global s
    n=s.count(old)
    assert n==cnt, (n, old[:80])
    s=s.replace(old,new)
# A: inner bags first
rep('''    res["bags"] = bag_items
''','''    # fixer1l: nested bags (a bag that is an item of another bag) are packed first, so the outer bag packs the inner
    # bag's TENT (and carries its contents), not the inner bag's start points
    _order, _seen = [], set()

    def _visit(b_, stack=()):
        if b_ in _seen:
            return
        if b_ in stack:
            raise RuntimeError(f"bag nesting cycle at {b_}")
        for it_ in bag_items[b_]:
            if it_ in bag_items and it_ != b_:
                _visit(it_, stack + (b_,))
        _seen.add(b_)
        _order.append(b_)
    for b_ in list(bag_items):
        _visit(b_)
    bag_items = {b_: bag_items[b_] for b_ in _order}
    res["bags"] = bag_items
''')
# B: item_points uses the tent for a packed bag; move_item helper
rep('''    def item_points(name):
        bodies, _ = item_bodies(name)''','''    def item_points(name):
        if name in new_points:  # fixer1l: a nested bag already packed: its tent and its contents (was: its start points)
            return np.concatenate([new_points[name]] + [item_points(x) for x in bag_items.get(name, []) if x != name])
        bodies, _ = item_bodies(name)''')
rep('''    def art_root(path):''','''    def move_item(name, dw, R=None, about=None):
        """fixer1l: move a thing rigidly (R about `about`, then + dw). A nested bag already packed moves as its tent points
        with all its contents; its prim transform is never touched (the tent is written in world coordinates)."""
        from scipy.spatial.transform import Rotation as _Rot
        if name in new_points:
            P_ = new_points[name]
            if R is not None:
                P_ = about + (P_ - about) @ R.T
            new_points[name] = P_ + dw
            for x in bag_items.get(name, []):
                if x != name:
                    move_item(x, dw, R, about)
            return
        for b in item_bodies(name)[0]:
            p, q = pre.usd_pose(b)
            if R is not None:
                p, q = about + R @ (p - about), (_Rot.from_matrix(R) * _Rot.from_quat(q)).as_quat()
            L1.set_world_pose(stage, b, p + dw, q)

    def art_root(path):''')
# C: grid align rotation
rep('''                    from scipy.spatial.transform import Rotation as _Rot
                    for b in item_bodies(it)[0]:
                        p, q = pre.usd_pose(b)
                        L1.set_world_pose(stage, b, cw0 + Rw_ @ (p - cw0), (_Rot.from_matrix(Rw_) * _Rot.from_quat(q)).as_quat())
''','''                    move_item(it, np.zeros(3), Rw_, cw0)
''')
rep('''                dw = (tu - cu) * e1 + (tv - cv) * e2
                for b in item_bodies(it)[0]:
                    p, q = pre.usd_pose(b)
                    L1.set_world_pose(stage, b, p + dw, q)
''','''                dw = (tu - cu) * e1 + (tv - cv) * e2
                move_item(it, dw)
''')
# stacking: pad a nested bag by its film's rest offset
rep('''            Xl = Xs[it]
            fp = [Xl[:, 0].min(), Xl[:, 0].max(), Xl[:, 1].min(), Xl[:, 1].max()]''','''            Xl = Xs[it]
            pad = film_off[it][1] if it in new_points else 0.0  # fixer1l: a nested bag's film surface is its rest offset out
            fp = [Xl[:, 0].min() - pad, Xl[:, 0].max() + pad, Xl[:, 1].min() - pad, Xl[:, 1].max() + pad]''')
rep('''            d = (h0 + ro + gap) - float(Xl[:, 2].min())''','''            d = (h0 + ro + gap) - (float(Xl[:, 2].min()) - pad)''')
rep('''                    dj = (jtop + gap) - float(Xl[sel, 2].min())''','''                    dj = (jtop + gap) - (float(Xl[sel, 2].min()) - pad)''')
rep('''            bodies, frame = item_bodies(it)
            for b in bodies:
                p, q = pre.usd_pose(b)
                L1.set_world_pose(stage, b, p + d * n, q)
            fp_, fq_ = pre.usd_pose(frame)
            goal0.setdefault("poses", {})[it] = [*map(float, fp_), *map(float, fq_)]
            top_h = float(Xl[:, 2].max()) + d''','''            bodies, frame = item_bodies(it)
            move_item(it, d * n)
            if it not in new_points:
                fp_, fq_ = pre.usd_pose(frame)
                goal0.setdefault("poses", {})[it] = [*map(float, fp_), *map(float, fq_)]
            top_h = float(Xl[:, 2].max()) + pad + d''')
# centring
rep('''            for it in items:
                for b in item_bodies(it)[0]:
                    p, q = pre.usd_pose(b)
                    L1.set_world_pose(stage, b, p + dw, q)
                _, frame = item_bodies(it)
                fp_, fq_ = pre.usd_pose(frame)
                goal0["poses"][it] = [*map(float, fp_), *map(float, fq_)]''','''            for it in items:
                move_item(it, dw)
                if it not in new_points:
                    _, frame = item_bodies(it)
                    fp_, fq_ = pre.usd_pose(frame)
                    goal0["poses"][it] = [*map(float, fp_), *map(float, fq_)]''')
# frames per bag
rep('''        Bm = np.stack([e1, e2, n], 1)
        Fl = (F - c0) @ Bm''','''        Bm = np.stack([e1, e2, n], 1)
        bag_frame[bag] = (c0, Bm)
        Fl = (F - c0) @ Bm''')
rep('''    new_points, layers_info, item_shift = {}, {}, {}
    all_items''','''    new_points, layers_info, item_shift, bag_frame = {}, {}, {}, {}
    all_items''')
# after the bag loop: refresh the goal poses of every rigid item (a nested bag's contents moved with it)
rep('''    res["layers"], res["items"] = layers_info, item_shift
''','''    for it in all_items:  # fixer1l: final poses (a nested bag's contents move with it when the outer bag packs it)
        if it not in new_points:
            _, frame = item_bodies(it)
            fp_, fq_ = pre.usd_pose(frame)
            goal0.setdefault("poses", {})[it] = [*map(float, fp_), *map(float, fq_)]
    res["layers"], res["items"] = layers_info, item_shift
''')
# E: clearance vs a nested bag = its tent's box (in this bag's frame), padded by its rest offset
rep('''                if it == bag:  # fixer1k: a nested bag is an item of its outer bag, never of itself (was a self-item: its own film read inside its own box)
                    continue
                for lo, hi, p, q in pre._collider_obbs(it):''','''                if it == bag:  # fixer1k: a nested bag is an item of its outer bag, never of itself (was a self-item: its own film read inside its own box)
                    continue
                if it in new_points:
                    # fixer1l: a nested bag: the box of its TENT in this bag's frame, out by its rest offset (was: _collider_obbs
                    # from the USD points, i.e. its start shape)
                    c0_, Bm_ = bag_frame[bag]
                    Ti = (new_points[it] - c0_) @ Bm_
                    obbs_ = [(Ti.min(0) - film_off[it][1], Ti.max(0) + film_off[it][1], c0_, de.mat_to_quat(Bm_) if hasattr(de, "mat_to_quat") else None)]
                else:
                    obbs_ = pre._collider_obbs(it)
                for lo, hi, p, q in obbs_:''')
rep('''                    Lc = (S - p) @ de.qmat(q)''','''                    Lc = (S - p) @ (bag_frame[bag][1] if it in new_points else de.qmat(q))''')
# G: a nested bag is not held as a rigid body
rep('''    for it in all_items:
        bodies, _ = item_bodies(it)
        roots = {art_root(b) for b in bodies} - {None}''','''    for it in all_items:
        if it in new_points:  # fixer1l: a nested bag is draped with the rest, not held (it has no rigid body)
            continue
        bodies, _ = item_bodies(it)
        roots = {art_root(b) for b in bodies} - {None}''')
rep('''        ibod = sorted({b for it in all_items for b in item_bodies(it)[0]})''','''        ibod = sorted({b for it in all_items if it not in new_points for b in item_bodies(it)[0]})''')
open(p,'w').write(s); print("patched")
