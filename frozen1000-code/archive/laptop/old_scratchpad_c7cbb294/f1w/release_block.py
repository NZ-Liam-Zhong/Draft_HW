    if cfg.get("release_settle") and not a.start:
        # fixer1w (2026-11-13): cfg release_settle {"min_s", "max_s"}: after the drape the held items (kinematic bodies and
        # world-fixed articulation links) are RELEASED inside the draped film and settle with it under gravity, so the goal
        # holds each item where the film actually carries it (was: held at the flat-start film height; the film sank under
        # them during the drape, L1 released them -> they dropped 2-6 mm, tilted, film caught in the hinge seam, f36866f8).
        # Same release/settle rule as START mode (item and film speed < 5 mm/s); the gate below runs on the settled state.
        rcfg = cfg["release_settle"]
        r_min, r_max = float(rcfg.get("min_s", 1.0)), float(rcfg.get("max_s", 4.0))
        WR0 = {b: live.deform_points(p) for b, p in dps_r.items()}
        sim.detach_stage()
        lg3: dict = {}
        L1.apply_deformable_points(stage, {"deformable_points": {b: {"points": Wb.tolist(), "frame": "world"}
                                                                 for b, Wb in {**W, **WR0}.items()}}, pre, lg3)
        if lg3.get("errors"):
            raise RuntimeError(f"release film write: {lg3['errors']}")
        for hb in held:
            if "(articulation" in hb:
                continue
            UsdPhysics.RigidBodyAPI(stage.GetPrimAtPath(hb)).CreateKinematicEnabledAttr(False)
        for jp in [str(p_.GetPath()) for p_ in stage.GetPrimAtPath("/root").GetChildren() if p_.GetName().startswith("_a1hold_")]:
            UsdPhysics.Joint(stage.GetPrimAtPath(jp)).CreateJointEnabledAttr(False)
        sim.attach_stage(stage_id)
        live = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
        live.deform_ref = {**pre.deform_ref, **{dps[b]: np.asarray(Wb, float) for b, Wb in W.items()}}
        for name, state in ((gl.get("device_states") or {}).items()):
            live.set_device_state(name, state)
        rig_r = sorted(pre.rigid)
        R0 = {r: live.pose(r) for r in rig_r}
        ibod_r = sorted({b for it in all_items if it not in new_points and not _is_deform(it) for b in item_bodies(it)[0]})
        prevI = {r: R0[r][0] for r in ibod_r}
        prev = {b: live.deform_points(p) for b, p in dps.items()}
        t_r, chunk, rtrace = 0.0, max(1, int(round(0.25 * hz))), []
        while True:
            for _ in range(chunk):
                sim.simulate(dt, t)
                sim.fetch_results()
                t += dt
                t_r += dt
                live.on_step(t)
            el = chunk * dt
            curI = {r: live.pose(r)[0] for r in ibod_r}
            cur = {b: live.deform_points(p) for b, p in dps.items()}
            vi = max([float(np.linalg.norm(curI[r] - prevI[r])) for r in ibod_r] or [0.0]) / el
            vf = max(float(np.percentile(np.linalg.norm(cur[b] - prev[b], axis=1), 95)) for b in dps) / el
            rtrace.append({"t": round(t_r, 3), "item_max_speed_mps": round(vi, 4), "film_p95_speed_mps": round(vf, 4)})
            prevI, prev = curI, cur
            r_settled = vi < 0.005 and vf < 0.005
            if (t_r >= r_min - 1e-9 and r_settled) or t_r >= r_max - 1e-9:
                break
        W = {b: live.deform_points(p) for b, p in dps.items()}
        R1 = {r: live.pose(r) for r in rig_r}
        drift_r, tilt_r = {}, {}
        for r in ibod_r:
            drift_r[r] = round(float(np.linalg.norm(R1[r][0] - R0[r][0])), 5)
            tilt_r[r] = round(math.degrees(2 * math.acos(min(1.0, abs(float(np.dot(R1[r][1], R0[r][1])))))), 2)
        # the goal: every item body at its settled pose (frame first, then its other bodies; apply_goal applies in order)
        for it in all_items:
            if it in new_points or _is_deform(it):
                continue
            bods_, frame_ = item_bodies(it)
            if it in (goal0.get("poses") or {}):
                goal0["poses"][it] = [*map(float, R1[frame_][0]), *map(float, R1[frame_][1])]
            for b_ in bods_:
                if b_ != frame_:
                    goal0["poses"][b_] = [*map(float, R1[b_][0]), *map(float, R1[b_][1])]
        other_r = {}
        for r in rig_r:
            if r not in ibod_r:
                d_ = float(np.linalg.norm(R1[r][0] - R0[r][0]))
                if d_ > 0.001:
                    other_r[r] = round(d_, 5)
                    goal0["poses"][r] = [*map(float, R1[r][0]), *map(float, R1[r][1])]
        res["release_settle"] = {"settled": r_settled, "settle_s": round(t_r, 3), "trace": rtrace,
                                 "item_drift_m": drift_r, "item_tilt_deg": tilt_r,
                                 "item_drift_max_m": round(max(drift_r.values() or [0.0]), 5),
                                 "other_moved_bodies_gt_1mm_written_to_goal": other_r}
        if not r_settled:
            res["release_settle"]["note"] = "NOT settled at max_s: gate fails"
        dump()
