# settle_rig.py <twin_dir> <nsteps>: per bridge tick, pad mirror actor z/v and liner-node z spread over the pad
import sys, types, numpy as np
from pathlib import Path
sp = Path(sys.argv[1]).resolve() / 'scene.py'; N = int(sys.argv[2])
sys.path.insert(0, str(sp.parent)); sys.modules.setdefault("scene", types.ModuleType("scene"))
import robosimstudio, robosimstudio.paths as _paths
_r = _paths._candidate_roots; _paths._candidate_roots = lambda: [sp.parent, *_r()]
import os; os.chdir(sp.parent)
import robosimstudio.engines.superdex.bridge as BR
import robosimstudio.scene.mechanisms as M
_mk = M.stick_pins
def sp_(entity, spec, body):
    f = _mk(entity, spec, body)
    def make(model, state):
        print('PINS made at tick', CNT[0], flush=True); return f(model, state)
    return make
M.stick_pins = sp_
_tick = BR.SuperdexBridge.tick
CNT = [0]
C = np.array([-.085, -.035])
def tick(self, state, dt):
    pm = [m for m in self.mirrors if m.body == 18]
    def rep(tag):
        q = state.particle_q.numpy(); sel = (np.linalg.norm(q[:, :2] - C, axis=1) < .03) & (q[:, 2] > .73) & (q[:, 2] < .80)
        z = q[sel, 2]
        s = ''
        if pm:
            a = pm[0].actor; r = a.get_root_transform(); s = 'act z %.5f dyn %s' % (float(list(r.translation)[2]), pm[0].dynamic)
            if pm[0].dynamic: s += ' v ' + str(np.round(np.asarray(a.get_linear_velocity(), float), 4).tolist())
        print('T', CNT[0], tag, s, 'body z %.5f' % float(state.body_q.numpy()[18][2]), 'liner n', int(sel.sum()),
              'z mm min/med/max', np.round((np.percentile(z, [0, 50, 100]) - .75) * 1e3, 2).tolist() if sel.any() else '-', flush=True)
    if CNT[0] < 6: rep('pre ')
    _tick(self, state, dt)
    if CNT[0] < 120: rep('post')
    CNT[0] += 1
BR.SuperdexBridge.tick = tick
from robosimstudio_real2sim_agent.scenefile import run_scene_file
print('robosimstudio', robosimstudio.__file__)
L = run_scene_file(sp); sim = L.sim
print('BUILT at tick', CNT[0])
sim.run(N).sync()
