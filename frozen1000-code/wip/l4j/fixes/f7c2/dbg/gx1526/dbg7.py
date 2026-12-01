import sys, numpy as np
import robosimstudio.engines.superdex.bridge as BR
_tick = BR.SuperdexBridge.tick
CNT = [0]
def tick(self, state, dt):
    _tick(self, state, dt)
    CNT[0] += 1
    pm = [m for m in self.mirrors if m.body == 18]
    if not pm or CNT[0] > 400: return
    pm = pm[0]; a = pm.actor; r = a.get_root_transform()
    try:
        q = None
        for e in self.actors_by_world.get(0, ()):
            if e.get('name') == 'release_liner':
                q = e
        lz = ''
    except Exception: lz = ''
    print('TICK', CNT[0], 'teleport', self.rig.teleport, 'dyn', pm.dynamic, 'act z %.4f' % float(list(r.translation)[2]), 'v', np.round(np.asarray(a.get_linear_velocity(), float), 3).tolist() if pm.dynamic else '', 'riders', len(self._riders), 'body z %.4f' % float(state.body_q.numpy()[18][2]), 'handed', np.round(self._dynamic_handed.get(18, (np.zeros(3),))[0], 3).tolist(), 'out', np.round(self._dynamic_out.get(18, np.zeros(6))[:3], 3).tolist(), flush=True)
BR.SuperdexBridge.tick = tick
sys.argv = sys.argv[1:]
exec(open(sys.argv[0]).read())
