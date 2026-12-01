"""Thread-cap A/B on D (2026-11-06). Same scene, same GPU, one page after the other:
N = production renderer; T = shadow renderer whose config caps carb.tasking and TBB to 4 threads.
Per phase: wall seconds and page CPU core-seconds. Proof the cap applied: the page's thread counts by name."""
import os, subprocess, time, collections, json
SC = "/home/rss/tmp/embtest_scene/GX011224/scene.py"; B = "/home/rss/tmp/captest"
PY = "/home/rss/rss/robosimstudio/.venv/bin/python"; CWD = "/home/rss/rss/robosimstudio"
subprocess.run(["rm", "-rf", B]); os.makedirs(B)
def env(pp):
    e = dict(os.environ); e.update(CUDA_VISIBLE_DEVICES="2", ROBOSIMSTUDIO_SUPERDEX_THREADS="4", OMP_NUM_THREADS="4", PYTHONPATH=pp); return e
def ctl(v, pp, *a, t=900):
    return subprocess.run([PY, "-m", "robosimstudio_real2sim_agent.ctl", "--run-dir", f"{B}/{v}", *a], cwd=CWD, env=env(pp),
                          capture_output=True, text=True, timeout=t).stdout
def cpu(pid):
    f = open(f"/proc/{pid}/stat").read().rsplit(")", 1)[1].split(); return (int(f[11]) + int(f[12])) / os.sysconf("SC_CLK_TCK")
def threads(pid):
    c = collections.Counter()
    for t in os.listdir(f"/proc/{pid}/task"):
        try: c[open(f"/proc/{pid}/task/{t}/comm").read().strip().rstrip("0123456789")] += 1
        except OSError: pass
    return c
out = {}
for v, pp in (("N", "/home/rss/rss/robosimstudio"), ("T", "/home/rss/tmp/ovrtx_shadow4:/home/rss/rss/robosimstudio")):
    os.makedirs(f"{B}/{v}")
    ctl(v, pp, "up", "--port", "8195", "--scene", SC, "--no-watch")
    pid = int(open(f"{B}/{v}/serve.pid").read().split()[0])
    r = {"pid": pid}
    def phase(name, *a):
        c0, t0 = cpu(pid), time.time(); o = ctl(v, pp, *a); r[name] = (round(time.time() - t0, 1), round(cpu(pid) - c0, 1))
        if "error" in o: r[name + "_err"] = o.strip().splitlines()[-1][:150]
    phase("warm_snapshot", "snapshot")
    th = threads(pid); r["threads"] = {k: th[k] for k in ("carb.tasking", "tbb.worker", "python", "tf_XLAEigen") if th[k]}
    for i in range(3): phase(f"snapshot{i}", "snapshot")
    phase("run300", "run", "300")
    c0 = cpu(pid); time.sleep(30); r["idle30_cores"] = round((cpu(pid) - c0) / 30, 2)
    ctl(v, pp, "quit", t=60); time.sleep(5)
    try: os.kill(pid, 9)
    except ProcessLookupError: pass
    out[v] = r; print(v, json.dumps(r), flush=True)
