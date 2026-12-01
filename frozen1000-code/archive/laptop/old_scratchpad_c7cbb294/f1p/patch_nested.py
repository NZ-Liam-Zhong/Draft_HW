import sys,hashlib
src,dst=sys.argv[1:3]; s=open(src).read()
def rep(old,new,cnt=1):
    global s
    assert s.count(old)==cnt,(old[:70],s.count(old)); s=s.replace(old,new)
rep('''            plateaus.append((fp, top_h + clear + TENT_MARGIN))
''','''            _npc = (cfg.get("nested_profile") or {}).get(bag)
            if it in new_points and _npc:
                # fixer1p: cfg nested_profile {outer_bag: {"cell_m": c}}: a nested bag (its tent + contents) is a height
                # profile, not one box: one plateau per c x c cell of its points (its flat seams stay low, only the
                # part over its contents is tall). Off unless the cfg names the outer bag.
                _c = float(_npc.get("cell_m", 0.01))
                _ku = np.floor((Xl[:, 0] - Xl[:, 0].min()) / _c).astype(int)
                _kv = np.floor((Xl[:, 1] - Xl[:, 1].min()) / _c).astype(int)
                _cells = 0
                for _k in set(zip(_ku.tolist(), _kv.tolist())):
                    _m = (_ku == _k[0]) & (_kv == _k[1])
                    _X = Xl[_m]
                    plateaus.append(([_X[:, 0].min() - pad, _X[:, 0].max() + pad, _X[:, 1].min() - pad, _X[:, 1].max() + pad],
                                     float(_X[:, 2].max()) + pad + d + clear + TENT_MARGIN))
                    _cells += 1
                res.setdefault("nested_profile", {})[f"{it}|{bag}"] = {"cell_m": _c, "cells": _cells}
            else:
                plateaus.append((fp, top_h + clear + TENT_MARGIN))
''')
rep('''        side = Xr[:, 2] > (h0 + Htop_) / 2  # above the items' mid-height: top film
''','''        side = Xr[:, 2] > (h0 + Htop_) / 2  # above the items' mid-height: top film
        _prof = bool((cfg.get("nested_profile") or {}).get(bag)) and layers_info[bag].get("tent_mode") == "lifted"
        if _prof:  # fixer1p: the top film is the top layer (not "above mid-height": over the low cells it is low)
            side = np.zeros(len(Xr), bool)
            side[top] = True
            _ex = cm + float(np.median(lr0))  # out by one film edge too: an edge from a tall cell to a low one keeps its midpoint clear
            _pl = [(fp[0] - _ex, fp[1] + _ex, fp[2] - _ex, fp[3] + _ex, H) for fp, H in plateaus]
''')
rep('''            up = inb & side & (Xr[:, 2] < Htop_)
            Xr[up, 2] = Htop_
''','''            if _prof:  # fixer1p: the floor under the top film is the plateau height at that point (the profile)
                _fl = np.full(len(Xr), -np.inf)
                for _a0, _a1, _b0, _b1, _H in _pl:
                    _in = (Xr[:, 0] > _a0) & (Xr[:, 0] < _a1) & (Xr[:, 1] > _b0) & (Xr[:, 1] < _b1)
                    _fl[_in] = np.maximum(_fl[_in], _H)
                up = side & (Xr[:, 2] < _fl)
                Xr[up, 2] = _fl[up]
            else:
                up = inb & side & (Xr[:, 2] < Htop_)
                Xr[up, 2] = Htop_
''')
rep('''                    obbs_ = [(Ti.min(0) - film_off[it][1], Ti.max(0) + film_off[it][1], c0_, None)]
''','''                    obbs_ = [(Ti.min(0) - film_off[it][1], Ti.max(0) + film_off[it][1], c0_, None)]
                    _npc = (cfg.get("nested_profile") or {}).get(bag)
                    if _npc:  # fixer1p: the nested bag's own tent, cell by cell (its contents are checked as items)
                        _c = float(_npc.get("cell_m", 0.01))
                        _ku = np.floor((Ti[:, 0] - Ti[:, 0].min()) / _c).astype(int)
                        _kv = np.floor((Ti[:, 1] - Ti[:, 1].min()) / _c).astype(int)
                        obbs_ = []
                        for _k in set(zip(_ku.tolist(), _kv.tolist())):
                            _X = Ti[(_ku == _k[0]) & (_kv == _k[1])]
                            obbs_.append((_X.min(0) - film_off[it][1], _X.max(0) + film_off[it][1], c0_, None))
''')
open(dst,"w").write(s); print(hashlib.md5(s.encode()).hexdigest()[:8])
