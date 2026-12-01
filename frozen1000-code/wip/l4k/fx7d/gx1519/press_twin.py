"""Press GX011519's stamp onto card_1 in the twin (MuJoCo): carry the housing over card_1, set it down, push 24 N."""
import sys, json
sys.path.append(sys.argv[2]); sys.path.append("/home/test/rss/robosimstudio")
import numpy as np
import importlib.util as _u
_sp=_u.spec_from_file_location('stl', sys.argv[2] + '/tests/test_stamp_latch_cpu.py'); _mod=_u.module_from_spec(_sp); _sp.loader.exec_module(_mod); _push=_mod._push
from robosimstudio_real2sim_agent.scenefile import run_scene_file
import robosimstudio.core.mechanisms as M
L = run_scene_file(sys.argv[1]); sim = L.sim; lab = list(sim.model.body_label)
st = [i for i, n in enumerate(lab) if n.split("/")[-1] == "stamp_1" or n == "stamp_1"][0]
hz = int(sim.pipeline.control_hz); m = sim.mechanisms["impressions"] if False else sim.mechanisms["stamp_impressions"]
q = sim.pipeline.state_0.body_q.numpy(); c1 = [i for i, n in enumerate(lab) if n.split("/")[-1] == "card_1"][0]
p = q[c1][:3]; z0 = float(q[st][2])
for t in ((q[st][0], q[st][1], z0 + 0.05), (p[0], p[1], z0 + 0.05), (p[0], p[1], p[2] + 0.0005 + 0.012 + 0.035 + 0.001)):
    _push(sim, {}, hz // 2, hold={st: t})
sim.run(hz // 4)
_push(sim, {st: (0, 0, -24.0)}, hz // 2); sim.run(hz // 2)
print(json.dumps({"lib": M.__file__, "presses": m.presses, "stamped": list(m.stamped), "events": m.stamp_events}))
