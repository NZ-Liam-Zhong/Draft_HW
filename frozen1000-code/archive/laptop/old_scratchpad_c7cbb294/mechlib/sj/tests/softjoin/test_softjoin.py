"""Soft parts in rss.snap / rss.plug / rss.join: forms at build, holds at rest, rides its body, separates past the
break force, re-forms when brought back (a join does not), set_state, reset. Usage: test_softjoin.py [cuda|cpu]"""
import json, math, sys, time
from pathlib import Path
import numpy as np

DEV = sys.argv[1] if len(sys.argv) > 1 else "cuda"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import test_device_moving_lib as lib
from robosimstudio.core.math import quat_to_mat

results = {}


def check(name, ok, **info):
    results[name] = {"ok": bool(ok), **info}
    print(("PASS " if ok else "FAIL ") + name, json.dumps(info, default=lambda v: round(float(v), 6) if np.isscalar(v) else str(v)))


ns = {"__name__": "scene"}
exec(compile((HERE / "scene.py").read_text(), "scene.py", "exec"), ns)
t0 = time.time()
sim = ns["scene"].build(device=DEV)
print("built", round(time.time() - t0, 1), "s")
hz = int(sim.pipeline.control_hz)
M = sim.mechanisms
pad, spare, cord, ribbon = M["pad_snap"], M["spare_snap"], M["cord_plug"], M["ribbon_join"]
labels = list(sim.model.body_label)
cap, cap2, port = (labels.index(n) for n in ("cap", "cap2", "port"))
bridge = M.bridge_of("pad")


def P():
    return sim.pipeline.state_0.particle_q.numpy().astype(float)


def B():
    return sim.pipeline.state_0.body_q.numpy().astype(float)


def in_body(m, b):
    q, bq = P()[m.pins[0].nodes], B()[b]
    return (q - bq[:3]) @ quat_to_mat(bq[3:7])


def carry(entity, idx, fn, steps, stiffness=300.0):
    """A hand holding ``idx`` (model particles of ``entity``) at ``fn(t)`` (world [n, 3]), t in [0, 1]."""
    pid = bridge.pin_nodes(entity, idx, fn(0.0), stiffness=stiffness)
    for k in range(1, steps + 1):
        bridge.set_pin_targets(pid, fn(k / steps))
        sim.run(1)
    return pid


# 1. built: the held ones hold their patch, the separate one holds nothing; at rest nothing moves
check("forms_at_build", pad.state == "snapped" and cord.state == "plugged" and ribbon.state == "joined"
      and spare.state == "separate" and pad.report()["held"] and cord.report()["held"] and ribbon.report()["held"]
      and not spare.report()["held"], patch_nodes={m.name: m.report()["patch_nodes"] for m in M})
p0, b0 = P(), B()
sim.run(2 * hz)
dp, db = float(np.abs(P() - p0).max()), float(np.linalg.norm(B()[:, :3] - b0[:, :3], axis=1).max())
check("rest_still", dp < 0.001 and db < 0.001 and all(m.breaks == 0 for m in M) and pad.state == "snapped",
      particle_drift_mm=dp * 1e3, body_drift_mm=db * 1e3, peak_force_n={m.name: m.peak_force for m in M})

# 2. the cap lifted 6 cm and turned 30 deg: the pad rides it, still snapped
kern = lib.make_hand(sim)
loc0 = in_body(pad, cap)
bc = B()[cap]
for k in range(1, 2 * hz + 1):
    s_ = min(1.0, k / (1.5 * hz)); s_ = s_ * s_ * (3 - 2 * s_); a_ = s_ * math.pi / 6
    lib.run_hand(sim, kern, cap, bc[:3] + np.array([0, 0, 0.06]) * s_, (math.sin(a_ / 2), 0, 0, math.cos(a_ / 2)), 1, k=3000.0)
ride = float(np.linalg.norm(in_body(pad, cap) - loc0, axis=1).max())
check("rides_lifted_body", pad.state == "snapped" and ride < 0.002 and B()[cap][2] > bc[2] + 0.05,
      patch_offset_on_cap_mm=ride * 1e3, peak_force_n=pad.peak_force)
lib.run_hand(sim, kern, cap, bc[:3] + np.array([0, 0, 0.0005]), (0, 0, 0, 1), int(1.5 * hz), k=3000.0)
sim.run(hz)

# 3. the pad pulled up by its top layer: it lets go past 1 N (the 0.3 kg cap stays down)
pn = pad.pins[0]
padall = np.asarray(sim.scene.handles.deformables["pad"].particles)
x = P()[padall]
top = padall[x[:, 2] > x[:, 2].max() - 1e-4]
t0_ = P()[top]
pid = carry("pad", top, lambda t: t0_ + np.array([0, 0, 0.05 * t]), int(1.5 * hz), stiffness=400.0)
check("separates_past_break", pad.state == "separate" and pad.breaks == 1 and B()[cap][2] < bc[2] + 0.003,
      state=pad.state, peak_force_n=pad.peak_force, events=pad.events, cap_z=B()[cap][2])

# 4. brought back home: re-forms (drawn in), and holds once let go
home = P()[padall]
bq = B()[cap]
anchors_w = bq[:3] + pn.local @ quat_to_mat(bq[3:7]).T
# where the whole pad goes: its held nodes on their anchors, the rest moved with them
shift = anchors_w.mean(axis=0) - P()[pn.nodes].mean(axis=0)
bridge.unpin(pid)
pid = carry("pad", padall, lambda t: home + shift * t + np.array([0, 0, 0.004]) * (1 - t), int(1.0 * hz), stiffness=400.0)
sim.run(int(0.5 * hz))
bridge.unpin(pid)
sim.run(hz)
x1 = P()
sim.run(hz)
check("reforms_when_brought_back", pad.state == "snapped" and pad.snaps == 1 and float(np.abs(P() - x1).max()) < 0.001,
      state=pad.state, snaps=pad.snaps, gap_mm=pad.gap * 1e3, angle=pad.angle, events=pad.events)

# 5. the cord unplugged: its end pulled up 3 cm; then pushed back in along the axis: plugged again
cn = cord.pins[0]
end0 = P()[cn.nodes]
pid = carry("cord", cn.nodes, lambda t: end0 + np.array([0, 0, 0.03 * t]), hz, stiffness=400.0)
check("unplugs_past_break", cord.state == "unplugged" and cord.breaks == 1, peak_force_n=cord.peak_force,
      events=cord.events)
bridge.set_pin_targets(pid, end0 + np.array([-0.01, 0, 0.03]))
sim.run(int(0.3 * hz))
bridge.unpin(pid)
pid = carry("cord", cn.nodes, lambda t: end0 + np.array([-0.01, 0, 0.03]) * (1 - t), hz, stiffness=400.0)
bridge.unpin(pid)
sim.run(hz)
check("replugs_when_pushed_home", cord.state == "plugged" and cord.snaps == 1, state=cord.state, gap_mm=cord.gap * 1e3,
      angle=cord.angle, events=cord.events)

# 6. the ribbon pulled off its join: breaks, and laid back it stays broken (a join never re-forms)
rn = ribbon.pins[0]
rall = np.asarray(sim.scene.handles.deformables["ribbon"].particles)
r0 = P()[rall]
pid = carry("ribbon", rall, lambda t: r0 + np.array([0, 0, 0.03 * t]), hz, stiffness=300.0)
broke = ribbon.state == "broken"
bridge.unpin(pid)
pid = carry("ribbon", rall, lambda t: r0 + np.array([0, 0, 0.03 * (1 - t)]), hz, stiffness=300.0)
bridge.unpin(pid)
sim.run(hz)
check("join_breaks_and_stays_broken", broke and ribbon.state == "broken" and ribbon.snaps == 0,
      state=ribbon.state, peak_force_n=ribbon.peak_force)

# 7. the spare pad (built separate on the table, mated on cap2) carried onto cap2: it snaps there
sn = spare.pins[0]
sall = np.asarray(sim.scene.handles.deformables["spare"].particles)
s0 = P()[sall]
bq2 = B()[cap2]
goal = bq2[:3] + np.array([0.0, 0.0, 0.0135])
lift_ = np.array([0, 0, 0.04])
def path(t):
    c0 = s0.mean(axis=0)
    if t < 0.3:
        c = c0 + lift_ * (t / 0.3)
    elif t < 0.7:
        c = c0 + lift_ + (goal + lift_ - c0 - lift_) * ((t - 0.3) / 0.4)
    else:
        c = goal + lift_ * (1 - (t - 0.7) / 0.3)
    return s0 - c0 + c
pid = carry("spare", sall, path, int(2 * hz), stiffness=400.0)
sim.run(int(0.3 * hz))
bridge.unpin(pid)
sim.run(hz)
loc = in_body(spare, cap2)
check("separate_with_mated_snaps_when_fitted", spare.state == "snapped" and spare.snaps == 1,
      state=spare.state, gap_mm=spare.gap * 1e3, angle=spare.angle, patch_nodes=len(sn.nodes), events=spare.events,
      breaks=spare.breaks, peak_force_n=spare.peak_force, armed=spare.armed, radius=spare.radius,
      anchors_z=[float(sn.local[:, 2].min()), float(sn.local[:, 2].max())],
      centre_on_cap2=np.round(loc.mean(axis=0), 4).tolist())

# 8. set_state, and its state read
M.set_state("pad_snap", "separate")
sim.run(int(0.2 * hz))
check("set_state_separate", pad.state == "separate" and not pad.report()["held"])
M.set_state("pad_snap", "snapped")
sim.run(hz)
check("set_state_snapped_draws_home", pad.state == "snapped" and pad.report()["held"] and pad.gap < 0.002,
      gap_mm=pad.gap * 1e3)
states = M.states()
check("state_reads", states == {"pad_snap": "snapped", "spare_snap": "snapped", "cord_plug": "plugged",
                                "ribbon_join": "broken"}, states=states)

# 9. reset: every mechanism back to its initial state, held as built, and the scene still
sim.reset()
sim.run(hz)
x2 = P()
sim.run(hz)
check("reset", M.states() == {"pad_snap": "snapped", "spare_snap": "separate", "cord_plug": "plugged",
                              "ribbon_join": "joined"} and pad.report()["held"] and ribbon.report()["held"]
      and not spare.report()["held"] and all(m.breaks == 0 and m.snaps == 0 for m in M)
      and float(np.abs(P() - x2).max()) < 0.001 and float(np.abs(P() - p0).max()) < 0.003,
      states=M.states(), drift_mm=float(np.abs(P() - x2).max()) * 1e3, from_start_mm=float(np.abs(P() - p0).max()) * 1e3)
check("finite", bool(sim.state_is_finite()))
print(json.dumps({"all_ok": all(r["ok"] for r in results.values()), "failed": [k for k, r in results.items() if not r["ok"]]}))
(HERE / "softjoin_result.json").write_text(json.dumps(results, indent=1, default=str))
