"""sdx_bench.py <twin dir> <threads> <steps>: steps/s of a superdex scene with the engine's worker threads capped."""
import os
import sys
import time
from pathlib import Path

twin, threads, steps = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
sys.path.insert(0, str(twin))
os.chdir(twin)
from robosimstudio.engines.superdex.bridge import ensure_initialized

ensure_initialized(threads)  # first caller wins
from robosimstudio_real2sim_agent.scenefile import run_scene_file

t0 = time.time()
sim = run_scene_file(twin / "scene.py").sim
t1 = time.time()
sim.run(10).sync()
t2 = time.time()
sim.run(steps).sync()
t3 = time.time()
cpu = os.times()
print(f"RESULT threads={threads} load={t1-t0:.0f}s steps={steps} wall={t3-t2:.1f}s steps_per_s={steps/(t3-t2):.2f} "
      f"cpu_user={cpu.user:.0f}s loadavg={os.getloadavg()[0]:.0f}", flush=True)
