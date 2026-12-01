import sys
s=open(sys.argv[1]).read()
old='''        # every OTHER deformable (stock bags the packed bag lies on, ...) at its settled shape too: the goal is the whole'''
assert s.count(old)==1
new='''        # fixer1ac: every seal / stick strip on a packed bag's lips at its settled pose too (was: only strips that moved
        # > 1 mm during the release; the rest were left to Level 1's best-fit placement from the export pose, 1-7 mm off
        # the lips the film settled with -> the attachments tug the lips: f36866f8 bag_1 crept 5 cm standalone)
        _strips_w = []
        for _d in pre.mech.values():
            _prm = _d.get("params") or {}
            _bag = _prm.get("bag") or (_prm.get("soft") or {}).get("path") or _prm.get("sheet")
            if _d.get("type") in ("seal", "stick") and _bag and any(_p == _bag or _p.startswith(_bag) for _p in list(dps.values()) + list(dps_r.values())):
                _sc = "/root/Mechanisms/" + str(_d.get("name")) + "/"
                for r in rig_r:
                    if r.startswith(_sc):
                        goal0["poses"][r] = [*map(float, R1[r][0]), *map(float, R1[r][1])]
                        _strips_w.append(r)
        # every OTHER deformable (stock bags the packed bag lies on, ...) at its settled shape too: the goal is the whole'''
s=s.replace(old,new)
old2='''"other_deformables_not_rewritten_at_release": od_skip,'''
assert s.count(old2)==1
s=s.replace(old2, old2+''' "strip_poses_written_to_goal": len(_strips_w),''')
open(sys.argv[2],"w").write(s)
