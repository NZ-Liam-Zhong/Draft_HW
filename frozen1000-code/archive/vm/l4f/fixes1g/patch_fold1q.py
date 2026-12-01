# fixer1q: cfg-gated fold-after-pack (goal-construction tooling, coordinator ruling 2026-11-13, like the wallet fold fold1i)
# cfg "fold_after_pack": {bag: {"tip_points": [...], "offset_m": 0.009, "settle_s": 1.5}}
# after the drape, the bag's flap (the lip-layer vertices past the other layer's mouth edge) is folded 180 deg over the mouth onto
# the outside of the other layer: a flap vertex at rest distance d past the mouth goes to the other layer's DRAPED surface at rest
# distance d inside the mouth (same position along the mouth), offset_m out along that layer's outward normal; then a settle.
import sys
p=sys.argv[1]; s=open(p).read()
anchor="    W = {b: live.deform_points(p) for b, p in dps.items()}\n    # gate: the evaluator's own measures\n"
assert s.count(anchor)==1
add='''    W = {b: live.deform_points(p) for b, p in dps.items()}
    if cfg.get("fold_after_pack"):
        from scipy.spatial import cKDTree as _KD
        folded = {}
        for fb, fc in cfg["fold_after_pack"].items():
            S = np.asarray(pre.deform_ref[dps[fb]], float); Wb = np.asarray(W[fb], float).copy()
            c_ = S.mean(0); _, _, Vt = np.linalg.svd(S - c_); nrm = Vt[2]
            tip = np.asarray(fc["tip_points"], int); vdir = S[tip[-1]] - S[tip[0]]; vdir -= nrm * (vdir @ nrm); vdir /= np.linalg.norm(vdir)
            udir = np.cross(nrm, vdir)
            if (S[tip].mean(0) - c_) @ udir < 0: udir = -udir   # u runs from the bag body toward the flap tip
            U, V, Hh = (S - c_) @ udir, (S - c_) @ vdir, (S - c_) @ nrm
            # layers: split the rest points by their offset from the mid-plane; the lip layer holds the tip row
            hm = float(np.median(Hh)); lay = Hh > hm
            if np.ptp(Hh) < 1e-4:
                raise RuntimeError(f"fold {fb}: rest layers are coplanar, cannot split them")
            lipL = bool(np.median(lay[tip])); oth = np.where(lay != lipL)[0]; lipv = np.where(lay == lipL)[0]
            um = float(U[oth].max()); flap = lipv[U[lipv] > um + 1e-3]
            if not len(flap) or not set(tip.tolist()) <= set(flap.tolist()):
                raise RuntimeError(f"fold {fb}: flap vertices not found past the mouth (u_mouth {um:.4f})")
            kd = _KD(np.c_[U[oth], V[oth]])
            ocen = Wb[oth].mean(0); lcen = Wb[lipv[U[lipv] <= um + 1e-3]].mean(0)
            off = float(fc.get("offset_m", 0.009))
            for k in flap:
                d = U[k] - um
                dd, ii = kd.query([um - d, V[k]], k=4); w_ = 1.0 / np.maximum(dd, 1e-4); w_ /= w_.sum()
                q = (Wb[oth[ii]] * w_[:, None]).sum(0)
                # outward normal of the other layer at q: local plane fit, pointing away from the lip layer
                _, nb = kd.query([um - d, V[k]], k=8); Qn = Wb[oth[nb]] - Wb[oth[nb]].mean(0)
                n_ = np.linalg.svd(Qn)[2][2]
                if n_ @ (ocen - lcen) < 0: n_ = -n_
                Wb[k] = q + off * n_
            folded[fb] = Wb
            res.setdefault("fold_after_pack", {})[fb] = {"flap_vertices": int(len(flap)), "u_mouth_m": round(um, 4),
                "flap_len_m": round(float(U[flap].max() - um), 4), "offset_m": off}
        sim.detach_stage()
        lgf: dict = {}
        L1.apply_deformable_points(stage, {"deformable_points": {b: {"points": Wb.tolist(), "frame": "world"} for b, Wb in folded.items()}}, pre, lgf)
        if lgf.get("errors"):
            raise RuntimeError(f"fold write: {lgf['errors']}")
        sim.attach_stage(stage_id)
        live = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
        live.deform_ref = pre.deform_ref
        for name, state in ((gl.get("device_states") or {}).items()):
            live.set_device_state(name, state)
        fs = max(float(fc.get("settle_s", 1.5)) for fc in cfg["fold_after_pack"].values())
        t = 0.0
        for i in range(int(math.ceil(fs * hz))):
            sim.simulate(dt, t); sim.fetch_results(); t += dt; live.on_step(t)
        W = {b: live.deform_points(p) for b, p in dps.items()}
        for fb, fc in cfg["fold_after_pack"].items():
            tp = np.asarray(fc["tip_points"], int); res["fold_after_pack"][fb]["tip_drop_after_settle_m"] = round(float(
                np.linalg.norm(W[fb][tp].mean(0) - folded[fb][tp].mean(0))), 4)
            if fc.get("target_points"):
                res["fold_after_pack"][fb]["tip_target_centroid_m"] = round(float(np.linalg.norm(
                    W[fb][tp].mean(0) - W[fb][np.asarray(fc["target_points"], int)].mean(0))), 4)
        dump()
    # gate: the evaluator's own measures
'''
s=s.replace(anchor,add)
open(p,"w").write(s); print("patched")
