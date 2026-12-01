import sys, runpy, numpy as np
import robosimstudio.engines.superdex.bridge as BR
_t = BR.SuperdexBridge.tick; N = [0]
def tick(self, state, dt):
    _t(self, state, dt); N[0] += 1
    if N[0] in (1, 2, 5, 7):
        loc = np.concatenate([l for _, l in self._riders.values()]) if self._riders else np.zeros((0, 3))
        lab = [e for e in self.actors]
        q = state.particle_q.numpy()
        print("KLP tick", N[0], "riders", len(self._riders), "local z mm", np.round(np.percentile(loc[:, 2], [0, 50, 100]) * 1e3, 3).tolist() if len(loc) else "-",
              "particles z mm", np.round(np.percentile(q[:, 2], [0, 50, 100]) * 1e3, 3).tolist(), "body z mm", round(float(state.body_q.numpy()[0][2]) * 1e3, 3), flush=True)
    if N[0] > 8: return
BR.SuperdexBridge.tick = tick
sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name="__main__")
