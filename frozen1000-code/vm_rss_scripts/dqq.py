"""Doability queue: keep N scenes running at once, start the next the moment one ends (GCP, 2026-11-12).
    python3 dqq.py scenes.txt --keys ~/.claude-rss/k1.env,~/.claude-rss/k2.env --slots 3 [--minutes 180]
scenes.txt: one scene id per line; scenes with a result.json in ~/rss/doability/<id>/ are skipped.
--level level2op: one "sid<TAB>group_index" per line (plan_level2op.py writes it); results in
~/rss/doab_level2op/<sid>__g<k>/; sessions default to 25 min.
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
def _work(line):
    """Queue line -> (scene, group or None, work folder). level2op lines are "sid<TAB>group_index"."""
    parts = line.split()
    sid, grp = parts[0], (int(parts[1]) if a.level == "level2op" and len(parts) > 1 else None)
    base = Path.home() / "rss" / ("doability" if a.level == "rss" else "doab_" + a.level)
    return sid, grp, base / (sid if grp is None else f"{sid}__g{grp}")


if a.level == "level2op" and a.minutes == 180:
    a.minutes = 25  # level2op sessions are capped at 25 min unless --minutes says otherwise
todo = [s.strip() for s in open(a.scenes) if s.strip() and not s.lstrip().startswith("#")
        and not (_work(s.strip())[2] / "result.json").exists()]
if a.level == "level2op":
    bad = [s for s in todo if _work(s)[1] is None]
    if bad:
        sys.exit(f"level2op queue lines must be 'sid<TAB>group_index': {bad[:3]}")
running = {}  # slot -> (scene, Popen)
k = 0; logdir = HERE / "dq_logs"; logdir.mkdir(exist_ok=True)
gpu_log = open(HERE / f"gpu_{a.agent}_{a.port_base}.log", "a")
while todo or running:
    for slot in range(a.slots):
        if slot in running and running[slot][1].poll() is not None:
            print(time.strftime("%H:%M:%S"), "done", running[slot][0], "exit", running[slot][1].returncode, flush=True)
            del running[slot]
        if slot not in running and todo:
            line = todo.pop(0)
            s, grp, _ = _work(line)
            kk = ["--key", str(keys[k % len(keys)])] if keys else []
            gg = ["--group", str(grp)] if grp is not None else []
            tag = s if grp is None else f"{s}__g{grp}"
            p = subprocess.Popen([str(PY), str(HERE / "dq.py"), s, *kk, *gg, "--agent", a.agent,
                                  "--port", str(a.port_base + slot), "--minutes", str(a.minutes), "--level", a.level],
                                 stdout=open(logdir / f"{tag}.out", "w"), stderr=subprocess.STDOUT)
            s = tag
            print(time.strftime("%H:%M:%S"), "start", s, "slot", slot, "agent", a.agent, "key", keys[k % len(keys)].name if keys else "-", flush=True)
            running[slot] = (s, p); k += 1
    q = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu", "--format=csv,noheader"],
                       capture_output=True, text=True).stdout.strip()
    gpu_log.write(f"{time.strftime('%H:%M:%S')} running={len(running)} {q}\n"); gpu_log.flush()
    time.sleep(30)
print("queue empty", flush=True)
