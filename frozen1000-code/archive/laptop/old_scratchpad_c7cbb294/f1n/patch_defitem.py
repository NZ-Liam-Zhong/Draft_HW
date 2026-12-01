import sys
src=open(sys.argv[1]).read()
def rep(a,b):
    global src
    assert src.count(a)==1, a[:60]; src=src.replace(a,b)
rep("""            pad = film_off[it][1] if it in new_points else 0.0  # fixer1l: a nested bag's film surface is its rest offset out""",
"""            pad = film_off[it][1] if it in new_points else 0.0  # fixer1l: a nested bag's film surface is its rest offset out
            if it not in new_points and _is_deform(it):
                # fixer1n: a deformable item that is not a bag (019ff5e2's adhesive label): its surface is its rest offset out
                pad = float(stage.GetPrimAtPath(pre.deformable_of(it)).GetAttribute("physxCollision:restOffset").Get() or 0.0005)""")
rep("""                else:
                    obbs_ = pre._collider_obbs(it)
                for lo, hi, p, q in obbs_:
                    Lc = (S - p) @ (bag_frame[bag][1] if it in new_points else de.qmat(q))""",
"""                elif _is_deform(it):
                    # fixer1n: a deformable non-bag item: the box of its points in this bag's frame, out by its rest offset
                    c0_, Bm_ = bag_frame[bag]
                    Ti = (pre.points(it, full=True) - c0_) @ Bm_
                    _ro = float(stage.GetPrimAtPath(pre.deformable_of(it)).GetAttribute("physxCollision:restOffset").Get() or 0.0005)
                    obbs_ = [(Ti.min(0) - _ro, Ti.max(0) + _ro, c0_, None)]
                else:
                    obbs_ = pre._collider_obbs(it)
                for lo, hi, p, q in obbs_:
                    Lc = (S - p) @ (bag_frame[bag][1] if (it in new_points or _is_deform(it)) else de.qmat(q))""")
rep("""        if it in new_points:  # fixer1l: a nested bag is draped with the rest, not held (it has no rigid body)
            continue""",
"""        if it in new_points:  # fixer1l: a nested bag is draped with the rest, not held (it has no rigid body)
            continue
        if _is_deform(it):  # fixer1n: a deformable item (a label) has no rigid body: draped with the film, never made kinematic
            res.setdefault("not_held_deformable", []).append(it)
            continue""")
open(sys.argv[2],'w').write(src)
