import sys
s=open(sys.argv[1]).read()
old='''    live._bag_points_now = None
    meas = live.measure_all(bag_checks)'''
assert s.count(old)==1
new='''    # fixer1ac DIAG: which film points are inside which item (item frame coords)
    _pd = {}
    for _key in pen:
        _it, _b = _key.split("|")
        _fr = live.body_of(_it) or live.prim_of(_it); _fp, _fq = live.pose(_fr); _R = de.qmat(_fq)
        _idx = [i for i in range(len(W[_b])) if int(live._film_inside_item(_it, W[_b][i:i + 1]))]
        _pd[_key] = {"idx": _idx, "local": [[round(float(v), 5) for v in ((W[_b][i] - _fp) @ _R)] for i in _idx],
                     "obbs": [[list(map(float, lo)), list(map(float, hi)), list(map(float, p)), list(map(float, q))] for lo, hi, p, q in live._collider_obbs(_it)],
                     "frame_pose": [list(map(float, _fp)), list(map(float, _fq))]}
    (out / "pen_points_diag.json").write_text(json.dumps(_pd, indent=1))
    live._bag_points_now = None
    meas = live.measure_all(bag_checks)'''
s=s.replace(old,new)
open(sys.argv[2],"w").write(s)
