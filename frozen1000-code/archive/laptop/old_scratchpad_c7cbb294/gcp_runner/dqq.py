"""Doability queue: keep N scenes running at once, start the next the moment one ends (GCP, 2026-11-12).
    python3 dqq.py scenes.txt --keys ~/.claude-rss/k1.env,~/.claude-rss/k2.env --slots 3 [--minutes 180]
scenes.txt: one scene id per line; scenes with a result.json in ~/rss/doability/<id>/ are skipped.
Keys are handed out round-robin per scene; each slot has its own page port (8201 + slot).
Raise --slots after reading gpu.log (GPU memory per page) -- the page only uses the GPU while a routine runs."""
import argparse, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = Path.home() / "rss" / "robosimstudio" / ".venv" / "bin" / "python"
ap = argparse.ArgumentParser()
ap.add_argument("scenes"); ap.add_argument("--keys", default=""); ap.add_argument("--slots", type=int, default=3)
ap.add_argument("--minutes", type=int, default=180)
ap.add_argument("--agent", default="claude"); ap.add_argument("--level", default="rss"); ap.add_argument("--port-base", type=int, default=8201)
a = ap.parse_args()
keys = [Path(k).expanduser() for k in a.keys.split(",") if k]
todo = [s.strip() for s in open(a.scenes) if s.strip()
        and not (Path.home() / "rss" / ("doability" if a.level == "rss" else "doab_" + a.level) / s.strip() / "result.json").exists()]
running = {}  # slot -> (scene, Popen)
k = 0; logdir = HERE / "dq_logs"; logdir.mkdir(exist_ok=True)
gpu_log = open(HERE / f"gpu_{a.agent}_{a.port_base}.log", "a")
while todo or running:
    for slot in range(a.slots):
        if slot in running and running[slot][1].poll() is not None:
            print(time.strftime("%H:%M:%S"), "done", running[slot][0], "exit", running[slot][1].returncode, flush=True)
            del running[slot]
        if slot not in running and todo:
            s = todo.pop(0)
            kk = ["--key", str(keys[k % len(keys)])] if keys else []
            p = subprocess.Popen([str(PY), str(HERE / "dq.py"), s, *kk, "--agent", a.agent,
                                  "--port", str(a.port_base + slot), "--minutes", str(a.minutes), "--level", a.level],
                                 stdout=open(logdir / f"{s}.out", "w"), stderr=subprocess.STDOUT)
            print(time.strftime("%H:%M:%S"), "start", s, "slot", slot, "agent", a.agent, "key", keys[k % len(keys)].name if keys else "-", flush=True)
            running[slot] = (s, p); k += 1
    q = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu", "--format=csv,noheader"],
                       capture_output=True, text=True).stdout.strip()
    gpu_log.write(f"{time.strftime('%H:%M:%S')} running={len(running)} {q}\n"); gpu_log.flush()
    time.sleep(30)
print("queue empty", flush=True)
