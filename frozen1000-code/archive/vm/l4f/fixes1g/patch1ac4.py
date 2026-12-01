import sys
s=open(sys.argv[1]).read()
def rep(old,new):
    global s
    assert s.count(old)==1,old[:70]; s=s.replace(old,new)
rep('''    pre = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=manifest)
''','''    pre = de.Scene(bundle, twin, stage, twin_info=info, physx=None, manifest=manifest)
    _strip0 = {r: pre.usd_pose(r) for r in pre.rigid if r.startswith("/root/Mechanisms/")}  # fixer1ac: export poses
''')
rep('''            raise RuntimeError(f"release film write: {lg3['errors']}")
''','''            raise RuntimeError(f"release film write: {lg3['errors']}")
        # fixer1ac cfg release_settle.strips_as_level1: each seal / stick strip on a packed bag's lips re-attached where
        # Level 1 puts it for this film (level1.apply_deformable_points: the best-fit rigid motion export film -> goal film of
        # the 8 lip vertices nearest the strip, applied to its export pose), so the settle starts from Level 1's own start
        # (f36866f8: strips 1-7 mm off their live poses in a fresh Level 1 tugged bag_1 5 cm)
        _strip_l1 = {}
        if rcfg.get("strips_as_level1"):
            for _d in pre.mech.values():
                _prm = _d.get("params") or {}
                _bag = _prm.get("bag") or (_prm.get("soft") or {}).get("path") or _prm.get("sheet")
                if _d.get("type") not in ("seal", "stick") or not _bag:
                    continue
                for _b, _pp in {**dps, **dps_r}.items():
                    _body = next((bb for bb, pp in pre.deformables.items() if pp == _pp), _pp)
                    if not (_bag == _body or _pp.startswith(_bag)):
                        continue
                    _S0 = np.asarray(pre.deform_ref[_pp], float)
                    _Wb = np.asarray({**W, **WR0}[_b], float)
                    for r in [r for r in pre.rigid if r.startswith("/root/Mechanisms/" + str(_d.get("name")) + "/")]:
                        _bp, _bq = (np.asarray(x, float) for x in _strip0[r])
                        _ix = np.argsort(np.linalg.norm(_S0 - _bp, axis=1))[:8]
                        _Rk, _tk = L1._kabsch(_S0[_ix], _Wb[_ix])
                        _np_ = _Rk @ _bp + _tk
                        L1.set_world_pose(stage, r, _np_, L1._quat_mul_R(_Rk, _bq))
                        _strip_l1[r] = round(float(np.linalg.norm(_np_ - np.asarray(Plive[r][0], float))), 5)
''')
rep('''"other_deformables_mode": _od_mode,''','''"other_deformables_mode": _od_mode, "strips_as_level1_moved_m": _strip_l1,''')
open(sys.argv[2],"w").write(s)
