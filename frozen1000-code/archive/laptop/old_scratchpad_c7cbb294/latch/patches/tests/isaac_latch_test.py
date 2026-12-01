"""In Isaac Sim's PhysX: open an exported bundle, push the latch's key(s) with a fingertip force
(omni.physx apply_force_at_pos, each step), step the bundle's rss_latch_runtime, and show the state toggling
and the screen's material binding / displayColor swapping. Usage (Isaac python):
isaac_latch_test.py <out_dir> <latch> [--at x,y,z (key frame)] [--key2 <body prim suffix>] [--gpu N]"""
import argparse, json, math, os, sys
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("out_dir"); ap.add_argument("latch")
ap.add_argument("--at", default="0,0,0"); ap.add_argument("--key2", default=None)
ap.add_argument("--force", type=float, default=5.0); ap.add_argument("--gpu", type=int, default=None)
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
try:
    import carb
    from omni.physx import get_physx_interface, get_physx_simulation_interface
    from pxr import PhysicsSchemaTools, Sdf, Usd, UsdShade, UsdUtils
    sys.path.insert(0, str(out))
    from rss_latch_runtime import LatchController, physx_pose_of, _rot, _compose

    def check(name, ok, **info):
        results[name] = {"ok": bool(ok), **info}
        print(("PASS " if ok else "FAIL ") + name, json.dumps(info, default=str)[:700], flush=True)

    physx, sim = get_physx_interface(), get_physx_simulation_interface()
    stage = Usd.Stage.Open(str(out / manifest["stage"]))
    latches = LatchController(stage)
    L = latches.items[a.latch]
    key = L.toggle if L.toggle is not None else L.sets[0][0]
    stage_id = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
    sim.attach_stage(stage_id)
    pose_of = physx_pose_of(stage)
    hz = float(manifest.get("physics_hz") or 120); dt, t = 1.0 / hz, 0.0
    at = [float(v) for v in a.at.split(",")]

    def look_now():
        out = {}
        for p in L.looks.get(L.state, {}):
            prim = stage.GetPrimAtPath(p)
            out[p] = (str(UsdShade.MaterialBindingAPI(prim).GetDirectBinding().GetMaterialPath()),
                      [round(float(v), 3) for v in (prim.GetAttribute("primvars:displayColor").Get() or [[0, 0, 0]])[0]])
        return out

    def look_ok():
        return all(v[0] == L.looks[L.state][p]["material"] for p, v in look_now().items())

    def run(seconds, body=None, offset=(0, 0, 0)):
        global t
        qs = []
        for _ in range(int(seconds * hz)):
            if body:
                p, q = pose_of(body)
                at_w = _compose((p, q), (list(offset), [0, 0, 0, 1]))[0]
                f = [-a.force * v for v in _rot(q, [0.0, 0.0, 1.0])]
                bid = PhysicsSchemaTools.sdfPathToInt(Sdf.Path(body))
                sim.wake_up(stage_id, bid)
                sim.apply_force_at_pos(stage_id, bid, carb.Float3(*f), carb.Float3(*at_w), "Force")
            sim.simulate(dt, t); sim.fetch_results(); t += dt
            latches.step(pose_of, t)
            qs.append(key.q)
        return qs

    run(0.5)
    check("isaac_rest_initial", L.state == manifest_state if (manifest_state := next(d["initial_state"] for d in manifest["mechanisms"] if d["name"] == a.latch)) else False
          and L.presses == 0 and look_ok(), state=L.state, q=key.q, look=look_now())
    q1 = run(0.25, key.body1, at); run(1.0)
    check("isaac_press_wakes_and_rebinds", L.presses == 1 and L.state != manifest_state and look_ok()
          and stage.GetPrimAtPath(L.scope).GetAttribute("rss:latch:state").Get() == L.state,
          state=L.state, q_pushed=max(q1, key=abs), q_released=key.q, look=look_now(), events=L.events)
    k2 = key.body1
    if a.key2:
        from pxr import UsdPhysics
        k2 = next(str(p.GetPath()) for p in stage.Traverse()
                  if str(p.GetPath()).endswith("/" + a.key2) and p.HasAPI(UsdPhysics.RigidBodyAPI))
        at = [0.0, 0.0, 0.0]
    run(0.25, k2, at); run(1.0)
    check("isaac_second_press_sleeps", L.presses == 2 and L.state == manifest_state and look_ok(),
          state=L.state, events=L.events, look=look_now())
    r = latches.reading(a.latch, sequence=["awake", "asleep"], min_presses=2)
    check("isaac_history_reading", r == manifest_state, reading=r)
    stage.GetRootLayer().Export(str(out / "latch_after_cycle.usda")) if False else None
except Exception as e:  # noqa: BLE001
    import traceback
    traceback.print_exc()
    results["exception"] = {"ok": False, "error": f"{type(e).__name__}: {e}"}
finally:
    ok = len(results) >= 4 and all(r["ok"] for r in results.values())
    (out / "isaac_latch_test.json").write_text(json.dumps({"all_ok": ok, "results": results}, indent=1, default=str))
    print(json.dumps({"isaac_latch_all_ok": ok}), flush=True)
    app.close()
