"""Latch lane (2026-11-06): in Isaac Sim's PhysX, open an exported bundle and toggle EVERY rss.latch in it twice
(asleep -> awake -> asleep, or the reverse for a latch built awake): press its key, let go, press again, let go,
stepping the bundle's own rss_latch_runtime. Passes when each press steps the state, the screen's material binding
follows, the second press brings it back to its initial state, and the history reading agrees.

Based on the latch developer's tests/isaac_latch_test.py. Differences: the latch(es) and keys come from the bundle
(a toggle key is pressed twice; with sets= the key that leaves the initial state first, then the one that brings it
back), and the key is pushed along its own joint: a slide (rss.button) by a force along the slide axis, a hinge
(an asset's key joint) by a force couple about the hinge axis -- signed the way the latch's press is, so no per-scene
contact point is needed. A press that does not register at 5 N is retried at 10 N, then 20 N (recorded).
Usage (Isaac python): isaac_latch_lane_test.py <out_dir> [--gpu N]   writes <out_dir>/isaac_latch_test.json"""
import argparse, json, os, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("out_dir"); ap.add_argument("--gpu", type=int, default=None)
a = ap.parse_args()
out = Path(a.out_dir).resolve()
manifest = json.loads((out / "manifest.json").read_text())
config = {"headless": True}
if a.gpu is not None:
    os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"; os.environ["CUDA_VISIBLE_DEVICES"] = str(a.gpu)
    config.update(active_cuda_gpus=[0], physics_gpu=0, multi_gpu=False)
from isaacsim import SimulationApp
app = SimulationApp(config)
results = {}


def check(name, ok, **info):
    results[name] = {"ok": bool(ok), **info}
    print(("PASS " if ok else "FAIL ") + name, json.dumps(info, default=str)[:900], flush=True)


try:
    import carb
    from pxr import PhysicsSchemaTools, Sdf, Usd, UsdPhysics, UsdShade, UsdUtils
    from omni.physx import get_physx_simulation_interface
    sys.path.insert(0, str(out))
    from rss_latch_runtime import LatchController, physx_pose_of, _rot, _compose

    latch_names = [d["name"] for d in manifest.get("mechanisms", []) if d.get("type") == "latch"]
    check("bundle_has_latch", bool(latch_names) and (out / "rss_latch_runtime.py").is_file(), latches=latch_names)
    if not latch_names:
        raise SystemExit
    sim = get_physx_simulation_interface()
    stage = Usd.Stage.Open(str(out / manifest["stage"]))
    latches = LatchController(stage)
    stage_id = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
    sim.attach_stage(stage_id)
    pose_of = physx_pose_of(stage)
    hz = float(manifest.get("physics_hz") or 120); dt = 1.0 / hz
    T = [0.0]

    def dynamic(path):
        p = stage.GetPrimAtPath(path) if path else None
        return bool(p) and p.HasAPI(UsdPhysics.RigidBodyAPI)

    def push_spec(key, force):
        """(body, world force, world point) pushing ``key`` in, along / about its joint axis."""
        s = 1.0 if key.press > 0 else -1.0
        body, f0side = key.body1, False
        if not dynamic(body) and dynamic(key.body0):
            body, f0side, s = key.body0, True, -s  # the key is the joint's body0: push it the other way
        w0 = _compose(pose_of(key.body0), key.f0)
        e = [0.0, 0.0, 0.0]; e[key.axis] = 1.0
        ax = _rot(w0[1], e)
        anchor = _compose(pose_of(body), key.f0 if f0side else key.f1)[0]
        if not key.revolute:
            return body, [s * force * v for v in ax], anchor, None
        # a couple about the hinge axis: +F*t at anchor + L*r, -F*t at anchor - L*r (t = axis x r): torque 2*F*L*axis
        ref = [1.0, 0.0, 0.0] if abs(ax[0]) < 0.9 else [0.0, 1.0, 0.0]
        r = [ax[1] * ref[2] - ax[2] * ref[1], ax[2] * ref[0] - ax[0] * ref[2], ax[0] * ref[1] - ax[1] * ref[0]]
        n = sum(v * v for v in r) ** 0.5; r = [v / n for v in r]
        t = [ax[1] * r[2] - ax[2] * r[1], ax[2] * r[0] - ax[0] * r[2], ax[0] * r[1] - ax[1] * r[0]]
        L = 0.01
        return body, [s * force * v for v in t], [anchor[i] + L * r[i] for i in range(3)], \
            ([-s * force * v for v in t], [anchor[i] - L * r[i] for i in range(3)])

    def run(seconds, key=None, force=5.0):
        qs = []
        for _ in range(int(seconds * hz)):
            if key is not None:
                body, f, at, second = push_spec(key, force)
                bid = PhysicsSchemaTools.sdfPathToInt(Sdf.Path(body))
                sim.wake_up(stage_id, bid)
                sim.apply_force_at_pos(stage_id, bid, carb.Float3(*f), carb.Float3(*at), "Force")
                if second:
                    sim.apply_force_at_pos(stage_id, bid, carb.Float3(*second[0]), carb.Float3(*second[1]), "Force")
            sim.simulate(dt, T[0]); sim.fetch_results(); T[0] += dt
            latches.step(pose_of, T[0])
            if key is not None:
                qs.append(key.q)
        return qs

    def press(L, key):
        """Push the key in for 0.25 s and let go for 1 s; harder if the press did not register."""
        n0, tried = L.presses, []
        for force in (5.0, 10.0, 20.0):
            qs = run(0.25, key, force); run(1.0)
            tried.append({"force_N": force, "q_max": max(qs, key=abs) if qs else None, "q_released": key.q})
            if L.presses > n0:
                break
        return tried

    run(0.5)
    for name in latch_names:
        L = latches.items[name]
        init = L.initial = next(d["initial_state"] for d in manifest["mechanisms"] if d["name"] == name)

        def look_now():
            o = {}
            for p in L.looks.get(L.state, {}) or {}:
                prim = stage.GetPrimAtPath(p)
                o[p] = str(UsdShade.MaterialBindingAPI(prim).GetDirectBinding().GetMaterialPath())
            return o

        def look_ok():
            want = L.looks.get(L.state, {}) or {}
            return all(v == want[p]["material"] for p, v in look_now().items())

        def scope_state():
            return stage.GetPrimAtPath(L.scope).GetAttribute("rss:latch:state").Get()

        if L.toggle is not None:
            k1 = k2 = L.toggle
        else:
            leave = [k for k, to in L.sets if to != init]
            back = [k for k, to in L.sets if to == init]
            k1, k2 = (leave[0] if leave else None), (back[0] if back else (L.toggle if L.toggle else None))
        check(f"{name}:keys", k1 is not None and k2 is not None, toggle=L.toggle is not None,
              sets=[(k.body1, to) for k, to in L.sets], screens=list((L.looks.get(init) or {}).keys()))
        if k1 is None or k2 is None:
            continue
        check(f"{name}:rest_initial", L.state == init and L.presses == 0 and look_ok(), state=L.state, q=k1.q,
              look=look_now())
        t1 = press(L, k1)
        check(f"{name}:press_1_toggles_and_rebinds", L.presses == 1 and L.state != init and look_ok()
              and scope_state() == L.state, state=L.state, pushes=t1, look=look_now(), events=L.events)
        other = L.state
        t2 = press(L, k2)
        check(f"{name}:press_2_back_to_initial", L.presses == 2 and L.state == init and look_ok()
              and scope_state() == L.state, state=L.state, pushes=t2, look=look_now(), events=L.events)
        r = latches.reading(name, sequence=[other, init], min_presses=2)
        check(f"{name}:history_reading", r == init, reading=r, sequence=[other, init])
        check(f"{name}:cycle", [e[1:] for e in L.events] == [[init, other], [other, init]] or
              [list(e[1:]) for e in L.events] == [[init, other], [other, init]],
              cycle=[init, other, init], events=L.events)
except SystemExit:
    pass
except Exception as e:  # noqa: BLE001
    import traceback
    traceback.print_exc()
    results["exception"] = {"ok": False, "error": f"{type(e).__name__}: {e}"}
finally:
    ok = len(results) >= 6 and all(r["ok"] for r in results.values())
    (out / "isaac_latch_test.json").write_text(json.dumps({"all_ok": ok, "results": results}, indent=1, default=str))
    print(json.dumps({"isaac_latch_all_ok": ok}), flush=True)
    app.close()
