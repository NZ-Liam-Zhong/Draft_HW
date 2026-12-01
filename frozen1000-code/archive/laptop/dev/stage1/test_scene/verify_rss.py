"""RSS-side checks of the stage-1 test scene: rest for 2 s, then pull the lid above and below its break force.

    python verify_rss.py [out.json]   (prints and writes JSON; exit 1 on a failed check)
"""

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import warp as wp

HERE = Path(__file__).resolve().parent


@wp.kernel
def _push(body: int, wrench: wp.array[wp.spatial_vector], body_f: wp.array[wp.spatial_vector]):
    wp.atomic_add(body_f, body, wrench[0])


def load_scene():
    spec = importlib.util.spec_from_file_location("stage1_scene", HERE / "scene.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.scene


def pull(sim, body: int, force_z: float, seconds: float, until=None) -> None:
    """Hold an upward force on ``body`` for ``seconds`` (a rigid_force hook), or until ``until()``, then remove it."""
    wrench = wp.array([[0.0, 0.0, force_z, 0.0, 0.0, 0.0]], dtype=wp.spatial_vector, device=sim.model.device)
    hook = lambda state, dt: wp.launch(_push, 1, inputs=[body, wrench], outputs=[state.body_f], device=sim.model.device)  # noqa: E731
    sim.pipeline.hooks.rigid_force.append(hook)
    sim.pipeline.invalidate_graph()
    for _ in range(int(seconds * sim.pipeline.control_hz)):
        sim.run(1)
        if until is not None and until():
            break
    sim.pipeline.hooks.rigid_force.remove(hook)
    sim.pipeline.invalidate_graph()


def main() -> int:
    out: dict = {}
    scene = load_scene()
    sim = scene.build()
    labels = list(sim.model.body_label)
    lid = labels.index("lid")
    hz = sim.pipeline.control_hz

    # (a) rest 2 s
    q0 = sim.pipeline.state_0.body_q.numpy().copy()
    sim.run(int(2.0 * hz))
    q1 = sim.pipeline.state_0.body_q.numpy()
    drift = {labels[i]: float(np.linalg.norm(q1[i, :3] - q0[i, :3])) for i in range(len(labels))}
    welds_on = sim.model.mujoco.equality_constraint_enabled.numpy().tolist()
    out["rest"] = {"drift_m": drift, "max_drift_m": max(drift.values()), "states": sim.mechanisms.states(),
                   "rows_enabled": welds_on}
    ok_rest = max(drift.values()) < 0.002 and all(welds_on) and sim.mechanisms.states() == {"lid_snap": "snapped", "glue": "joined"}

    break_force = sim.mechanisms["lid_snap"].spec.break_force
    weight = float(sim.model.body_mass.numpy()[lid]) * 9.81
    # (b1) below: the weld carries the pull less the lid's weight; 0.5x the break force is well under it
    sim.reset()
    pull(sim, lid, 0.5 * break_force, 1.0)
    below = sim.mechanisms["lid_snap"].report()
    ok_below = below["state"] == "snapped" and below["breaks"] == 0
    # (b2) above: the weld must carry 1.5x break force + weight - weight
    sim.reset()
    pull(sim, lid, 1.5 * break_force + weight, 1.0, until=lambda: sim.mechanisms["lid_snap"].breaks > 0)
    broke_at = sim.mechanisms["lid_snap"].report()
    # keep lifting it (now unheld) 10 mm clear, past the release tolerance, then let go
    pull(sim, lid, 1.5 * weight, 1.0, until=lambda: sim.mechanisms["lid_snap"].gap > 0.01)
    above = broke_at
    lid_z = float(sim.pipeline.state_0.body_q.numpy()[lid, 2])
    ok_above = above["breaks"] >= 1 and above["state"] == "separate"
    # (b3) the force removed, the lid falls back onto the case and the snap re-forms
    sim.run(int(1.0 * hz))
    resnap = sim.mechanisms["lid_snap"].report()
    ok_resnap = resnap["state"] == "snapped" and resnap["snaps"] >= 1
    out["pull_below"] = {**below, "applied_force_n": 0.5 * break_force, "lid_weight_n": weight}
    out["pull_above"] = {**above, "applied_force_n": 1.5 * break_force + weight, "lid_z_after_m": lid_z}
    out["resnap_after_release"] = resnap
    # (b4) the margin: a weld load of 0.9x the break force holds, 1.1x breaks
    margin = {}
    for k in (0.9, 1.1):
        sim.reset()
        pull(sim, lid, k * break_force + weight, 1.0)
        r = sim.mechanisms["lid_snap"].report()
        margin[f"{k}x"] = {"applied_force_n": k * break_force + weight, "breaks": r["breaks"], "peak_force_n": r["peak_force_n"]}
    out["break_margin"] = margin
    ok_margin = margin["0.9x"]["breaks"] == 0 and margin["1.1x"]["breaks"] >= 1
    out["glue_untouched"] = sim.mechanisms["glue"].report()
    out["checks"] = {"rest": ok_rest, "below_holds": ok_below, "above_breaks": ok_above, "resnaps": ok_resnap, "margin_0.9x_holds_1.1x_breaks": ok_margin}
    out["ok"] = all(out["checks"].values())
    text = json.dumps(out, indent=2)
    print(text)
    (Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "verify_rss.json").write_text(text)
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
