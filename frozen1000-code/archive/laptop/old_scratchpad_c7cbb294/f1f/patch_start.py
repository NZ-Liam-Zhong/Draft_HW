"""fixer1f: (1) bug fix: containment(item, REGION) checks crashed bag detection (deformable_of raises Unmeasurable for a
region name) -> treated as not-a-bag; (2) --start mode (agreed with the film agent): pack only cfg extra_items into the
bag at its START placement (no goal), drape, gate, then release the items and hold at rest; save film + poses."""
import sys
p = sys.argv[1]
s = open(p).read()
def rep(old, new, n=1):
    global s
    assert s.count(old) == n, (old[:80], s.count(old))
    s = s.replace(old, new)
rep('ap.add_argument("--goal", required=True)',
    'ap.add_argument("--goal")\nap.add_argument("--start", action="store_true")  # fixer1f: START mode (extra_items only, no goal)\n'
    'ap.add_argument("--start-hold-s", type=float, default=1.0)\nap.add_argument("--start-hold-max-s", type=float, default=4.0)')
rep('a = ap.parse_args()\n', 'a = ap.parse_args()\nif a.start:\n    a.no_l1 = True\nelif not a.goal:\n    ap.error("--goal is required (or --start)")\n')
rep('"goal_in": str(Path(a.goal).resolve())', '"goal_in": (str(Path(a.goal).resolve()) if a.goal and not a.start else None), "mode": "start" if a.start else "goal"')
rep('    goal0 = json.loads(Path(a.goal).read_text())\n', '    goal0 = json.loads(Path(a.goal).read_text()) if not a.start else {"poses": {}}\n')
rep('''    for c in checks:
        ar = c.get("args") or {}
        if c.get("measure") == "containment" and isinstance(ar.get("b"), str) and pre.deformable_of(ar["b"]) is not None \\''',
'''    def _is_deform(name):  # fixer1f: a containment b that is a region / rigid container is not a bag (was a crash)
        try:
            return pre.deformable_of(name) is not None
        except de.Unmeasurable:
            return False

    for c in ([] if a.start else checks):
        ar = c.get("args") or {}
        if c.get("measure") == "containment" and isinstance(ar.get("b"), str) and _is_deform(ar["b"]) \\''')
rep('''        if _b in bag_items:
            bag_items[_b] += [x for x in _ex if x not in bag_items[_b]]
''', '''        if _b in bag_items:
            bag_items[_b] += [x for x in _ex if x not in bag_items[_b]]
        elif a.start:
            # START mode: the bag's own contents at the start; gated with the task's own containment threshold for it
            _ref = next((c for c in checks if c.get("measure") == "containment" and (c.get("args") or {}).get("b") == _b),
                        {"op": ">=", "value": 0.9})
            bag_items[_b] = list(_ex)
            bag_checks += [{"measure": "containment", "args": {"a": x, "b": _b}, "op": _ref.get("op", ">="),
                            "value": _ref.get("value", 0.9), "_start_pack": True} for x in _ex]
''')
rep('''    res["gate"] = {"pass": gate, "finite": finite, "film_points_inside_items": pen, "checks": gate_checks}
''', '''    res["gate"] = {"pass": gate, "finite": finite, "film_points_inside_items": pen, "checks": gate_checks}
    if a.start and gate:
        # START mode: the draped film written as the start, the items released (dynamic), held at rest under gravity
        sim.detach_stage()
        lg2: dict = {}
        L1.apply_deformable_points(stage, {"deformable_points": {b: {"points": Wb.tolist(), "frame": "world"} for b, Wb in W.items()}}, pre, lg2)
        if lg2.get("errors"):
            raise RuntimeError(f"start film write: {lg2['errors']}")
        for hb in held:
            if "(articulation" in hb:
                raise RuntimeError("START mode: articulated items are not supported")
            UsdPhysics.RigidBodyAPI(stage.GetPrimAtPath(hb)).CreateKinematicEnabledAttr(False)
        sim.attach_stage(stage_id)
        live = de.Scene(bundle, twin, stage, twin_info=info, physx=physx, manifest=manifest)
        live.deform_ref = pre.deform_ref
        for name, state in ((gl.get("device_states") or {}).items()):
            live.set_device_state(name, state)
        rig = sorted(pre.rigid)
        P0 = {r: live.pose(r) for r in rig}
        ibod = sorted({b for it in all_items for b in item_bodies(it)[0]})
        prevI = {r: P0[r][0] for r in ibod}
        prev = {b: live.deform_points(p) for b, p in dps.items()}
        t_h, chunk, htrace = 0.0, max(1, int(round(0.25 * hz))), []
        while True:
            for _ in range(chunk):
                sim.simulate(dt, t)
                sim.fetch_results()
                t += dt
                t_h += dt
                live.on_step(t)
            el = chunk * dt
            curI = {r: live.pose(r)[0] for r in ibod}
            cur = {b: live.deform_points(p) for b, p in dps.items()}
            vi = max(float(np.linalg.norm(curI[r] - prevI[r])) for r in ibod) / el
            vf = max(float(np.percentile(np.linalg.norm(cur[b] - prev[b], axis=1), 95)) for b in dps) / el
            htrace.append({"t": round(t_h, 3), "item_max_speed_mps": round(vi, 4), "film_p95_speed_mps": round(vf, 4)})
            prevI, prev = curI, cur
            settled = vi < 0.005 and vf < 0.005
            if (t_h >= a.start_hold_s - 1e-9 and settled) or t_h >= a.start_hold_max_s - 1e-9:
                break
        W = {b: live.deform_points(p) for b, p in dps.items()}
        P1 = {r: live.pose(r) for r in rig}
        pen2 = {f"{it}|{b}": int(live._film_inside_item(it, Wb)) for b, Wb in W.items() for it in all_items}
        pen2 = {k: v for k, v in pen2.items() if v}
        live._bag_points_now = None
        meas2 = live.measure_all(bag_checks)
        hold_checks = []
        for c, r in zip(bag_checks, meas2):
            val = r.get("value") if isinstance(r, dict) else r
            hold_checks.append({"a": c["args"]["a"], "b": c["args"]["b"], "value": val,
                                "pass": bool(val is not None and de.compare(val, c.get("op"), c.get("value")))})
        fin2 = all(np.isfinite(Wb).all() for Wb in W.values())
        drift = {r: float(np.linalg.norm(P1[r][0] - P0[r][0])) for r in ibod}
        gate = bool(fin2 and not pen2 and all(g["pass"] for g in hold_checks) and settled)
        wxyz = lambda q: [float(q[3]), float(q[0]), float(q[1]), float(q[2])]
        sp = {"frame": "world", "quat_order": "wxyz", "bodies": {}, "other_moved_bodies": {},
              "source": "isaac_pack_new.py --start (fixer1f, 2026-11-13): extra_items packed into the bag at its start "
                        "placement, film draped round them (held), then released and held at rest in Isaac"}
        for it in all_items:
            bods, frame = item_bodies(it)
            sp["bodies"][it] = {"path": frame, "pos": [float(x) for x in P1[frame][0]], "quat": wxyz(P1[frame][1])}
            for b in bods[1:]:
                sp["bodies"][f"{it}:{b}"] = {"path": b, "pos": [float(x) for x in P1[b][0]], "quat": wxyz(P1[b][1])}
        for r in rig:
            if r not in ibod:
                d_ = float(np.linalg.norm(P1[r][0] - P0[r][0]))
                if d_ > 0.001:
                    sp["other_moved_bodies"][r] = {"pos": [float(x) for x in P1[r][0]], "quat": wxyz(P1[r][1]), "drift_during_hold_m": round(d_, 5)}
        res["start_hold"] = {"pass": gate, "settled": settled, "hold_s": round(t_h, 3), "trace": htrace, "finite": fin2,
                             "film_points_inside_items": pen2, "checks": hold_checks,
                             "item_settle_drift_max_m": round(max(drift.values()), 5),
                             "item_settle_drift_m": {k: round(v, 5) for k, v in drift.items()},
                             "other_moved_bodies_gt_1mm": len(sp["other_moved_bodies"])}
        (out / ("start_poses.json" if gate else "start_poses_GATE_FAILED.json")).write_text(json.dumps(sp, indent=1))
''')
open(p, "w").write(s)
print("patched")
