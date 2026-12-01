p="level1.py"; s=open(p).read()
old='                np.save(os.path.join(os.environ.get("F1V_DUMP", "/tmp"), f"f1v_end_{nm}.npy"), np.asarray(film, float))\n'
new=old+'''                import json as _j
                _pz = {}
                for _r in scene.rigid:
                    if "/Robots/Object" in _r:
                        _p, _q = scene.pose(_r)
                        _pz[_r] = [float(v) for v in list(_p) + list(_q)]
                open(os.path.join(os.environ.get("F1V_DUMP", "/tmp"), "f1v_end_poses.json"), "w").write(_j.dumps(_pz))
'''
assert s.count(old)==1; open(p,"w").write(s.replace(old,new)); print("patched")
