# tr_dbg.py SCRIPT ARGS: per tick charm-0 trace. TR_OLD=1 -> teleport tick uses zero outside (pre-patch)
import os, sys, runpy, numpy as np
import robosimstudio.engines.superdex.bridge as BR
_t = BR.SuperdexBridge.tick; N = [0]
_dt = BR.SuperdexBridge._dynamic_tick
def dtick(self, *a, **k):
    _dt(self, *a, **k)
    if os.environ.get("TR_OLD") == "1" and self.rig.teleport:
        for b in self._dynamic_rest: self._dynamic_rest[b] = np.zeros(6)
BR.SuperdexBridge._dynamic_tick = dtick
def tick(self, state, dt):
    m0 = [m for m in self.mirrors if m.dynamic][:1]
    tp = self.rig.teleport
    _t(self, state, dt); N[0] += 1
    if m0 and N[0] <= 8:
        m = m0[0]; b = m.body
        print("TR", N[0], "tp", tp, "sdx z %.5f" % float(list(m.actor.get_root_transform().translation)[2]), "vz %.4f" % float(m.actor.get_linear_velocity()[2]),
              "rigid z %.5f" % float(state.body_q.numpy()[b][2]), "handed", np.round(self._dynamic_handed.get(b, (np.zeros(3),))[0], 4).tolist(), flush=True)
BR.SuperdexBridge.tick = tick
sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name="__main__")
