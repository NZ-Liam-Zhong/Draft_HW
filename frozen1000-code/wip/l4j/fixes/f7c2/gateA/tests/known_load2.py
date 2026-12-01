"""f7c known-load test for the implicit fed-pin hand-back (dev; run with PYTHONPATH=<stage> for the patched copy).
known_load.py MASS_KG HOLD [SECONDS]: a strip (30x20x1.2 mm, MASS_KG) on a table, a paper label stuck on its top (rss.stick hold=HOLD, no break),
the label's nodes gripped and lifted 30 mm over 1 s, held. Reports per 0.1 s: strip z, tilt, and the bond pulls on the strip
(raw sum, and as handed back) vs its weight."""
import json, math, os, sys, numpy as np
import robosimstudio as rss
from robosimstudio_materials.cloth import ClothMaterialSpec
from robosimstudio.domains.capabilities import host_bridge
from robosimstudio.core.math import quat_to_mat
M, HOLD = float(sys.argv[1]), float(sys.argv[2]); SECS = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
paper = ClothMaterialSpec(shell="membrane", thickness=3.0e-4, areal_density=0.12, shell_young=1.0e6, particle_radius=1.5e-3, friction=0.6)
scene = rss.Scene(cell="void", physics=rss.SEAL_500HZ)
scene.add(rss.slab(name="table", at=(0.0, 0.0, -0.02), half=(0.3, 0.3, 0.02)))
scene.add(rss.box(name="strip", half=(0.015, 0.01, 0.0006), at=(0.0, 0.0, 0.0006), mass=M))
scene.add(rss.sheet(name="label", size=(0.03, 0.02), cells=(6, 4), at=(-0.015, -0.01, 0.0012 + 0.0015), material=paper, settle_frames=5))
scene.add(rss.stick("glue", "label", "strip", break_force=None, hold=HOLD))
sim = scene.build(device="cpu")
hz = int(sim.pipeline.control_hz); dt = 1.0 / hz
br = host_bridge(sim.pipeline, "label"); glue = sim.mechanisms["glue"]
ent = {e.name: e for e in sim.scene.entities if getattr(e, "name", "")}
lab = np.asarray(ent["label"].particles, np.int64)
q = lambda: sim.pipeline.state_0.particle_q.numpy().astype(np.float64)
base = q()[lab].copy()
pid = br.pin_nodes("label", lab, base, stiffness=3000.0)
g = 9.81
sid = None
names = list(sim.names()) if hasattr(sim, "names") else []
def sim_strip_body():
    return int(next(iter({br._riders[k][0] for k in br._riders})))
def strip_pose():
    return np.asarray(sim["strip"].pose, float)
rows = []
t = 0.0
nsteps = int(SECS * hz)
for i in range(nsteps):
    t = (i + 1) * dt
    lift = float(os.environ.get("KL_LIFT", "0.03")) * (0.5 - 0.5 * math.cos(math.pi * min(t / 1.0, 1.0)))
    pullx = float(os.environ.get("KL_PULLX", "0")) * (0.5 - 0.5 * math.cos(math.pi * min(t / 1.0, 1.0)))
    br.set_pin_targets(pid, base + np.array([pullx, 0.0, lift]))
    sim.run(1).sync()
    import os
    if os.environ.get("KL_TRACE") and float(os.environ.get("KL_T0", 0.94)) <= t <= float(os.environ.get("KL_T1", 1.2)):
        st = sim.pipeline.state_0; b = sim_strip_body()
        acc = getattr(br, "_acc", None)
        print("TR", round(t, 3), "z", round(strip_pose()[2] * 1000, 2), "v", np.round(st.body_qd.numpy()[b], 3).tolist(),
              "contact_raw", (np.round(acc._raw[b], 4).tolist() if acc is not None else None),
              "out", (np.round(acc._out[b], 4).tolist() if acc is not None else None), flush=True)
    if (i + 1) % max(1, hz // 10) == 0:
        p = strip_pose(); R = quat_to_mat(p[3:7]); tilt = math.degrees(math.acos(max(-1.0, min(1.0, R[2, 2]))))
        st = sim.pipeline.state_0
        reac = br.pin_reactions()
        poses = {b: np.asarray(st.body_q.numpy()[b], float) for b in {br._riders[k][0] for k in reac}} if reac else {}
        raw = sum((v.sum(0) for v in reac.values()), np.zeros(3))
        acc = getattr(br, "_acc", None)
        if acc is not None and hasattr(acc, "_direct"):
            hsum = acc._direct[sim_strip_body()][:3].copy()  # the bonds' wrench handed back at the last tick
        else:
            hsum = raw
        hand = reac
        fr = float(np.linalg.norm(hsum - raw)) / max(float(np.linalg.norm(raw)), M * g)  # handed vs raw bond sum, relative to max(raw, weight)
        rows.append({"rel_change": round(fr, 5), "t": round(t, 2), "z_mm": round(p[2] * 1000, 2), "tilt_deg": round(tilt, 2), "bonds": int(glue.bonds), "x_mm": round(p[0] * 1000, 3),
                     "raw_x_over_w": round(-raw[0] / (M * g), 4), "hand_x_over_w": round(-hsum[0] / (M * g), 4),
                     "raw_z_over_w": round(-raw[2] / (M * g), 4), "hand_z_over_w": round(-hand_z if False else -hsum[2] / (M * g), 4)})
        print(json.dumps(rows[-1]), flush=True)
fin = [r for r in rows if r["t"] >= SECS - 1.0]
print("SUMMARY", json.dumps({"mass": M, "hold": HOLD, "patched": hasattr(br, "_implicit_pulls"), "last1s_raw_mean": round(float(np.mean([r["raw_z_over_w"] for r in fin])), 4),
      "last1s_hand_mean": round(float(np.mean([r["hand_z_over_w"] for r in fin])), 4), "z_end_mm": rows[-1]["z_mm"], "x_end_mm": rows[-1]["x_mm"],
      "last1s_raw_x": round(float(np.mean([r["raw_x_over_w"] for r in fin])), 4), "last1s_hand_x": round(float(np.mean([r["hand_x_over_w"] for r in fin])), 4), "tilt_max": max(r["tilt_deg"] for r in rows), "rel_change_max_last1s": max(r["rel_change"] for r in fin)}))
