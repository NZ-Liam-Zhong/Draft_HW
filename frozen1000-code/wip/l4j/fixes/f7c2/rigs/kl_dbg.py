import sys, runpy, numpy as np
import robosimstudio.engines.superdex.bridge as BR
_t = BR.SuperdexBridge.tick; N = [0]
def tick(self, state, dt):
    tp = self.rig.teleport; _t(self, state, dt); N[0] += 1
    if tp or N[0] <= 3:
        print("KLDBG tick", N[0], "tp", tp, "dyn", [(m.body, m.dynamic) for m in self.mirrors if m.twin is not None or m.dynamic][:3],
              "rest", {b: np.round(v[:3], 4).tolist() for b, v in getattr(self, "_dynamic_rest", {}).items()},
              "out", {b: np.round(v[:3], 4).tolist() for b, v in self._dynamic_out.items()}, "riders", len(self._riders), flush=True)
BR.SuperdexBridge.tick = tick
sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name="__main__")
print("KLDBG ticks", N)
