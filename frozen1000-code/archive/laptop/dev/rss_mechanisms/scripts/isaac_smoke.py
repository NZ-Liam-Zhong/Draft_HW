"""Isaac Sim 6.2 smoke test for rss_mechanisms (run with Isaac's python on a GPU host)::

    PYTHONPATH=<dir containing rss_mechanisms> <isaac python> scripts/isaac_smoke.py [--gpu N] [--out report.json]

Builds a tiny stage in code: a kinematic box ("case") and a 1 kg dynamic box ("lid") hanging under it on one
FixedJoint (breakForce 50 N) that lives in ``/root/Mechanisms/lid_snap`` with an rss-mechanism/1 ``snap``
descriptor. Starts Isaac headless the way rss_isaac_export/isaac_check.py does (stage attached straight to PhysX,
no timeline), steps at 120 Hz with the controller ticking after every physics step, and:

- t = 1.0 s: pushes the lid down with 400 N for a few steps -> PhysX breaks the joint; the controller must move
  to ``separate`` (asserted: within 0.1 s of the push);
- t = 1.5 s: the lid has fallen (armed); teleport it back to 1 mm from the mated pose, at rest -> the controller
  must snap (``separate -> snapped``), re-anchoring the joint at the mated pose;
- t = 2.5 s: the lid must still hang at the mated pose (the re-enabled PhysX joint holds).

Writes a JSON report and exits non-zero on failure.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

HZ = 120.0
BREAK_FORCE = 50.0
PUSH_N = 400.0
PUSH_AT, TELEPORT_AT, END_AT = 1.0, 1.5, 2.5

CASE, LID = "/root/Objects/case", "/root/Objects/lid"
MECH = "/root/Mechanisms/lid_snap"
JOINT = MECH + "/snapped_0"
SIZE = 0.1
CASE_POS = (0.0, 0.0, 1.0)
MATED = {"p": [0.0, 0.0, -SIZE], "q": [0.0, 0.0, 0.0, 1.0]}  # lid in case frame

DESCRIPTOR = {
    "schema": "rss-mechanism/1",
    "name": "lid_snap",
    "type": "snap",
    "bodies": [CASE, LID],
    "initial_state": "snapped",
    "states": {"snapped": {"joints": [JOINT]}, "separate": {"joints": []}},
    "break": {"force": BREAK_FORCE, "torque": None, "from_state": "snapped", "to_state": "separate"},
    "triggers": {"snap": {"from_state": "separate", "to_state": "snapped",
                          "pos_tol_m": 0.002, "rot_tol_rad": 0.05, "release_pos_tol_m": 0.004}},
    "params": {"rel_pose": MATED},
}


def build_stage():
    from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics

    stage = Usd.Stage.CreateInMemory()
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.z)
    UsdGeom.SetStageMetersPerUnit(stage, 1.0)
    UsdPhysics.SetStageKilogramsPerUnit(stage, 1.0)
    root = UsdGeom.Xform.Define(stage, "/root")
    stage.SetDefaultPrim(root.GetPrim())
    scene = UsdPhysics.Scene.Define(stage, "/root/physicsScene")
    scene.CreateGravityDirectionAttr(Gf.Vec3f(0, 0, -1))
    scene.CreateGravityMagnitudeAttr(9.81)
    UsdGeom.Scope.Define(stage, "/root/Objects")

    def box(path, pos, kinematic):
        x = UsdGeom.Xform.Define(stage, path)
        x.AddTranslateOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Vec3d(*pos))
        x.AddOrientOp(UsdGeom.XformOp.PrecisionDouble).Set(Gf.Quatd(1, 0, 0, 0))
        c = UsdGeom.Cube.Define(stage, path + "/geom")
        c.CreateSizeAttr(SIZE)
        UsdPhysics.CollisionAPI.Apply(c.GetPrim())
        rb = UsdPhysics.RigidBodyAPI.Apply(x.GetPrim())
        rb.CreateKinematicEnabledAttr(kinematic)
        UsdPhysics.MassAPI.Apply(x.GetPrim()).CreateMassAttr(1.0)
        return x.GetPrim()

    box(CASE, CASE_POS, True)
    box(LID, (CASE_POS[0], CASE_POS[1], CASE_POS[2] - SIZE), False)

    UsdGeom.Scope.Define(stage, "/root/Mechanisms")
    scope = UsdGeom.Scope.Define(stage, MECH).GetPrim()
    scope.SetCustomDataByKey("rss:mechanism", json.dumps(DESCRIPTOR))
    j = UsdPhysics.FixedJoint.Define(stage, JOINT)
    j.CreateBody0Rel().SetTargets([Sdf.Path(CASE)])
    j.CreateBody1Rel().SetTargets([Sdf.Path(LID)])
    j.CreateLocalPos0Attr(Gf.Vec3f(0, 0, -SIZE / 2))
    j.CreateLocalRot0Attr(Gf.Quatf(1, 0, 0, 0))
    j.CreateLocalPos1Attr(Gf.Vec3f(0, 0, SIZE / 2))
    j.CreateLocalRot1Attr(Gf.Quatf(1, 0, 0, 0))
    j.CreateJointEnabledAttr(True)
    j.CreateBreakForceAttr(BREAK_FORCE)
    return stage


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gpu", type=int, default=None)
    ap.add_argument("--out", default="isaac_smoke.json")
    ap.add_argument("--watchdog-s", type=float, default=120.0)
    ap.add_argument("--no-residual", action="store_true", help="detect breaks only from PhysX JOINT_BREAK events")
    a = ap.parse_args(argv)

    config = {"headless": True}
    if a.gpu is not None:
        os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
        os.environ["CUDA_VISIBLE_DEVICES"] = str(a.gpu)
        config.update(active_cuda_gpus=[0], physics_gpu=0, multi_gpu=False)
    from isaacsim import SimulationApp

    app = SimulationApp(config)
    import faulthandler
    faulthandler.dump_traceback_later(a.watchdog_s, repeat=True)  # a hang prints every thread's stack
    report: dict = {"ok": False}
    checks: dict = {}
    try:
        import carb
        from omni.physx import get_physx_interface, get_physx_simulation_interface
        from pxr import Gf, PhysicsSchemaTools, UsdUtils

        import rss_mechanisms
        from rss_mechanisms import Controller
        from rss_mechanisms.adapters.isaac import IsaacAdapter
        from rss_mechanisms.poses import pose_error, relative

        report["rss_mechanisms_version"] = rss_mechanisms.__version__
        physx, sim = get_physx_interface(), get_physx_simulation_interface()
        stage = build_stage()
        stage_id = UsdUtils.StageCache.Get().Insert(stage).ToLongInt()
        sim.attach_stage(stage_id)
        print("RSS_MECH_SMOKE attached", flush=True)

        t = 0.0
        adapter = IsaacAdapter(stage, residual_check=not a.no_residual)
        sources = []  # break source per transition (the adapter clears it when the joint is re-enabled)
        ctl = Controller.from_stage(stage, adapter,
                                    on_event=lambda e: sources.append({**e.to_dict(), "sources": dict(adapter.break_source)}))
        lid_int = PhysicsSchemaTools.sdfPathToInt(LID)
        mated = ((0.0, 0.0, -SIZE), (0.0, 0.0, 0.0, 1.0))

        def rel_err():
            pa, pb = adapter.body_pose(CASE), adapter.body_pose(LID)
            return pose_error(relative(pa, pb), mated) if pa and pb else (math.nan, math.nan)

        trace = []
        pushed = teleported = False
        wall = time.time()
        n = int(round(END_AT * HZ))
        for i in range(n):
            if PUSH_AT <= t < PUSH_AT + 4 / HZ:
                pushed = True
                pb = adapter.body_pose(LID)
                sim.apply_force_at_pos(stage_id, lid_int, carb.Float3(0.0, 0.0, -PUSH_N),
                                       carb.Float3(*pb[0]), "Force")
            if not teleported and t >= TELEPORT_AT:
                teleported = True
                lid = stage.GetPrimAtPath(LID)
                checks["lid_z_before_teleport"] = adapter.body_pose(LID)[0][2]
                lid.GetAttribute("xformOp:translate").Set(
                    Gf.Vec3d(CASE_POS[0], CASE_POS[1], CASE_POS[2] - SIZE + 0.001))
                lid.GetAttribute("xformOp:orient").Set(Gf.Quatd(1, 0, 0, 0))
                lid.GetAttribute("physics:velocity").Set(Gf.Vec3f(0, 0, 0))
                lid.GetAttribute("physics:angularVelocity").Set(Gf.Vec3f(0, 0, 0))
            sim.simulate(1.0 / HZ, t)
            sim.fetch_results()
            t += 1.0 / HZ
            new = ctl.step()
            if i % 60 == 0 or new:
                print(f"RSS_MECH_SMOKE t={t:.3f} state={ctl.state('lid_snap')} new={[e.to_dict() for e in new]}", flush=True)
            dp, dr = rel_err()
            if new or i % 12 == 0 or (pushed and len(trace) < 200 and PUSH_AT <= t <= PUSH_AT + 0.1):
                trace.append({"t": round(t, 4), "adapter_t": round(adapter.now(), 4), "state": ctl.state("lid_snap"),
                              "dp_m": round(dp, 5), "dr_rad": round(dr, 5),
                              "jointEnabled": bool(stage.GetPrimAtPath(JOINT).GetAttribute("physics:jointEnabled").Get()),
                              **({"events": [e.to_dict() for e in new]} if new else {})})
            if abs(t - (TELEPORT_AT - 0.01)) < 0.5 / HZ:
                checks["state_before_teleport"] = ctl.state("lid_snap")
        final_err = rel_err()
        sim.detach_stage()
        adapter.close()

        events = ctl.event_log()
        brk = [e for e in events if (e["from_state"], e["to_state"]) == ("snapped", "separate")]
        snap = [e for e in events if (e["from_state"], e["to_state"]) == ("separate", "snapped")]
        checks.update(
            broke=bool(brk),
            break_time_s=brk[0]["time"] if brk else None,
            break_within_0p1s_of_push=bool(brk) and PUSH_AT <= brk[0]["time"] <= PUSH_AT + 0.1,
            break_reason=brk[0]["why"] if brk else None,
            break_source=sources[0]["sources"] if sources else None,
            resnapped=bool(snap),
            resnap_time_s=snap[0]["time"] if snap else None,
            final_state=ctl.state("lid_snap"),
            final_rel_err_m=final_err[0],
            final_rel_err_rad=final_err[1],
            held_after_resnap=final_err[0] < 0.005,
            n_events=len(events),
            adapter_time_s=adapter.now(),
            wall_s=round(time.time() - wall, 2),
        )
        report.update(checks=checks, events=events, trace=trace)
        report["ok"] = bool(checks["break_within_0p1s_of_push"] and checks.get("state_before_teleport") == "separate"
                            and checks["resnapped"] and checks["final_state"] == "snapped"
                            and checks["held_after_resnap"] and len(events) == 2)
    except Exception as exc:  # noqa: BLE001
        import traceback
        report.update(ok=False, error=f"{type(exc).__name__}: {exc}", tb=traceback.format_exc())
    Path(a.out).write_text(json.dumps(report, indent=2))
    print("RSS_MECH_SMOKE " + json.dumps({k: report.get(k) for k in ("ok", "checks", "events", "error")}, indent=2),
          flush=True)
    app.close()
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
