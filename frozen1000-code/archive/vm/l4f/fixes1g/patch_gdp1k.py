p="isaac_pack_new.py"; s=open(p).read()
a="""    goal0.pop("deformable_points", None)
"""
b="""    _goal_dp = goal0.pop("deformable_points", None) or {}  # fixer1k: kept; a bag the goal places by its points is packed THERE
"""
c="""        P = pre.deform_points(dp)  # posed (rigid) start shape, world
"""
d="""        P = pre.deform_points(dp)  # posed (rigid) start shape, world
        if bag in _goal_dp and not a.start:
            # fixer1k: the goal places this bag by its points (2dc16d71's zip bags), not by a pose: fit the flat rest onto
            # the GOAL shape (was: the start shape, so the items went to their goal poses and the bag stayed at its start)
            _sp = _goal_dp[bag]
            if _sp.get("frame", "world") != "world":
                raise RuntimeError(f"{bag}: goal deformable_points frame {_sp.get('frame')!r} not supported by the packer")
            _G = np.asarray(_sp["points"], float) if "points" in _sp else np.load(str(Path(a.goal).resolve().parent / _sp["file"])).astype(float)
            _G = _G.reshape(-1, 3)
            if len(_G) != len(P):
                raise RuntimeError(f"{bag}: goal deformable_points {len(_G)} != {len(P)} points")
            P = _G
            res.setdefault("bag_target", {})[bag] = "goal deformable_points"
"""
assert s.count(a)==1 and s.count(c)==1
open(p,"w").write(s.replace(a,b).replace(c,d)); print("patched")
