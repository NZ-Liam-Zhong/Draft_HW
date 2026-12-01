# probe_impl.py <twin_dir> [steps] [chunk] : tri2 probe_ef6f.py + (env F7C_IMPL=1) backward-Euler pin feedback (monkeypatch, dev only)
import os, sys, types, numpy as np
from pathlib import Path
from robosimstudio.engines.superdex import bridge as B
from robosimstudio.engines.pose import quat_rotate
from robosimstudio.core.mechanisms import quat_to_mat
IMPL = os.environ.get("F7C_IMPL") == "1"
STATS = {"calls": 0, "max_ratio": 0.0}
_tick = B.SuperdexBridge.tick
def tick(self, state, dt):
    self._f7c_state, self._f7c_dt = state, float(dt)
    return _tick(self, state, dt)
_react = B.SuperdexBridge.pin_reactions
def _skew(r):
    return np.array([[0, -r[2], r[1]], [r[2], 0, -r[0]], [-r[1], r[0], 0]])
def pin_reactions(self):
    out = _react(self)
    st = getattr(self, "_f7c_state", None)
    if not IMPL or st is None or not out:
        return out
    dt = self._f7c_dt
    m = self.model
    mass = m.body_mass.numpy(); inert = m.body_inertia.numpy(); comb = m.body_com.numpy()
    bq = st.body_q.numpy(); bqd = st.body_qd.numpy()
    g = np.asarray(m.gravity.numpy() if hasattr(m.gravity, "numpy") else m.gravity, float).reshape(-1)[:3]
    groups = {}
    for pin, pulls in out.items():
        body, local = self._riders[pin]
        groups.setdefault(body, []).append(pin)
    for body, pins in groups.items():
        mb = float(mass[body])
        if mb <= 0:
            continue
        pose = self._rider_prev.get(body)
        R = quat_to_mat(np.asarray(bq[body][3:7], float))
        com = np.asarray(bq[body][:3], float) + R @ comb[body]
        Iw = R @ np.asarray(inert[body], float).reshape(3, 3) @ R.T
        M = np.zeros((6, 6)); M[:3, :3] = mb * np.eye(3); M[3:, 3:] = Iw
        K = np.zeros((6, 6)); f = np.zeros(6)
        rs = {}
        for pin in pins:
            _, local = self._riders[pin]; k = float(self._pin_nodes[pin][2])
            pts = pose[:3] + local @ quat_to_mat(pose[3:7]).T
            r = pts - com; rs[pin] = (r, k)
            for ri, fi in zip(r, out[pin]):
                J = np.hstack([np.eye(3), -_skew(ri)])
                K += k * J.T @ J
                f += J.T @ fi
        v = np.asarray(bqd[body], float)  # [lin, ang] world (as _spin reads [3:6])
        Fext = np.concatenate([mb * g, np.zeros(3)])
        v1 = np.linalg.solve(M + dt * dt * K, M @ v + dt * (Fext + f))
        for pin in pins:
            r, k = rs[pin]
            dx = dt * (v1[:3][None, :] + np.cross(v1[3:][None, :], r))
            new = out[pin] - k * dx
            STATS["calls"] += 1
            a = np.linalg.norm(out[pin]); b = np.linalg.norm(new)
            if a > 1e-9: STATS["max_ratio"] = max(STATS["max_ratio"], b / a)
            out[pin] = new
    return out
B.SuperdexBridge.tick = tick
B.SuperdexBridge.pin_reactions = pin_reactions
sp = Path(sys.argv[1]).resolve() / 'scene.py'
sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio.paths as _paths
_r = _paths._candidate_roots; _paths._candidate_roots = lambda: [sp.parent, *_r()]
(sp.parent / 'run').mkdir(exist_ok=True)
from robosimstudio_real2sim_agent.scenefile import run_scene_file
L = run_scene_file(sp); sim = L.sim
N = int(sys.argv[2]) if len(sys.argv) > 2 else 100; C = int(sys.argv[3]) if len(sys.argv) > 3 else 5
names = set(sim.names())
def rep(t):
    s = sim['adhesive_strip'].pose; o = [f't={t:3d} strip {np.round(s[:3],4)} q {np.round(s[3:],3)}']
    for n in ('plastic_bag', 'release_liner'):
        if n in names:
            q = sim[n].particle_q; o.append(f'{n} x[{q[:,0].min():.4f},{q[:,0].max():.4f}] z[{q[:,2].min():.4f},{q[:,2].max():.4f}]')
    print(' | '.join(o), 'impl' if IMPL else 'base', STATS, flush=True)
rep(0)
for t in range(C, N + 1, C):
    sim.run(C).sync(); rep(t)
