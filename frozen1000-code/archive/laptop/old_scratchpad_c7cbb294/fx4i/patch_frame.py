p="isaac_pack_4h.py"; s=open(p).read()
old="""        _st = cfg.get("standing")
"""
new="""        _tcf = (cfg.get("topology_layers") or {}).get(bag) or {}
        if _tcf.get("frame") == "z_up_layout":
            # fixer4i: a creased rest tilts the PCA plane (bag_5: 2.4 deg, boxes read 25.5 mm tall, footprints overlap): the bag
            # frame is world up (the goal stacks the bags flat) with u along the layout closed end -> mouth
            _m = UsdGeom.Mesh(prim)
            _, _, _, _tg, _ = topo_layers(bag, _m.GetFaceVertexIndicesAttr().Get(), _m.GetFaceVertexCountsAttr().Get(), len(F))
            _nx = int(_tcf["cells"][0])
            n = np.array([0.0, 0.0, 1.0])
            _ax = F[_tg[_nx]].mean(0) - F[_tg[0]].mean(0)
            _ax = _ax - (_ax @ n) * n
            e1 = _ax / np.linalg.norm(_ax)
            res.setdefault("layout_frame", {})[bag] = {"pca_normal": np.round(v_[:, 0] * (1 if v_[2, 0] >= 0 else -1), 4).tolist(), "u": np.round(e1, 4).tolist()}
        _st = cfg.get("standing")
"""
assert s.count(old)==1; s=s.replace(old,new,1); open(p,"w").write(s); print("ok")
