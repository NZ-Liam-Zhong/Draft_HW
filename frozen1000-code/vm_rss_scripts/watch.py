"""Real-time watcher for the doability queues on this VM (2026-11-12). Prints one line per event, nothing otherwise:
start/done of a scene (with its verdict), a stalled agent (no log write for STALL_S), a long Isaac run (> ISAAC_S),
a queue process that died with scenes left, low memory, Python tracebacks in a driver's output. Polls every 20 s.
    python3 watch.py VMNAME [levels...]   (levels default: level1 level2)"""
import json, os, re, subprocess, sys, time
from pathlib import Path

VM = sys.argv[1]; LEVELS = sys.argv[2:] or ["level1", "level2", "level2a", "level2op"]
R = Path.home() / "rss"; STALL_S = 360; ISAAC_S = 420
T0 = time.time()
STATE = R / f"watch_state_{VM}.json"  # survives reconnects, so old events are not repeated
seen_lines, stalled, isaac_flag, dead, tb_seen, low = {}, set(), set(), set(), set(), False
try:
    _s = json.loads(STATE.read_text())
    seen_lines = {Path(k): v for k, v in _s.get("lines", {}).items()}; dead = set(_s.get("dead", [])); tb_seen = set(_s.get("tb", []))
    isaac_flag = set(_s.get("isaac", [])); stalled = set(_s.get("stalled", []))
except Exception:
    pass


def say(msg):
    print(f"[{VM} {time.strftime('%H:%M:%S')}] {msg}", flush=True)


def procs(pat):
    out = subprocess.run(["pgrep", "-af", pat], capture_output=True, text=True).stdout.splitlines()
    return [l for l in out if "pgrep" not in l and "watch.py" not in l]


while True:
    try:
        for lv in LEVELS:
            pats = {"level1": ["dqq_l1_*.log", "dqq_l1x_*.log", "dqq_l1f_*.log", "dqq_on_level1_*.log", "dqq_mig_level1_*.log"],
                    "level2": ["dqq_l2_*.log", "dqq_l2x_*.log", "dqq_on_level2_*.log", "dqq_mig_level2_*.log"],
                    "level2a": ["dqq_l2a_*.log", "dqq_on_level2a_*.log", "dqq_mig_level2a_*.log"],
                    "level2op": ["dqq_op_*.log", "dqq_l2op*.log", "dqq_level2op*.log", "dqq_auto_l2op*.log"]}[lv]
            for log in sorted({p for pat in pats for p in R.glob(pat)}):
                lines = log.read_text(errors="replace").splitlines()
                for l in lines[seen_lines.get(log, 0):]:
                    if " start " in l:
                        say(f"{lv} START {l.split(' start ')[1].split(' slot')[0]} ({log.stem[4:]})")
                    elif " done " in l:
                        sid = l.split(" done ")[1].split(" exit")[0]
                        res = R / f"doab_{lv}" / sid / "result.json"
                        v = "?"
                        try:
                            j = json.loads(res.read_text()); v = j.get("verdict_line", "?")
                            if j.get("held"): v += "  [HELD: scene changed or blocked tool call]"
                            if (j.get("tool_calls") or {}).get("blocked"): v += f"  blocked={j['tool_calls']['blocked']}"
                        except Exception as e:
                            v = f"(no result.json: {e.__class__.__name__})"
                        say(f"{lv} DONE {sid}: {v}  {l.split(' exit ')[-1] if ' exit ' in l else ''}")
                    elif "queue empty" in l:
                        say(f"{lv} queue {log.stem} EMPTY")
                    elif "Traceback" in l or "Error" in l:
                        say(f"{lv} queue {log.stem}: {l[:200]}")
                seen_lines[log] = len(lines)
                # a queue process that died while scenes remain
                name = log.stem
                alive = any(f"{name[4:]}.txt" in p or name.replace("dqq_", "") in p for p in procs("dqq.py"))
                if not alive and "queue empty" not in log.read_text(errors="replace") and name not in dead:
                    dead.add(name); say(f"{lv} QUEUE DIED {name} before finishing (last: {lines[-1][:120] if lines else '-'})")
            # per running scene: stalled agent log, driver tracebacks
            for d in (R / f"doab_{lv}").glob("*"):
                if (d / "result.json").exists():
                    continue
                jl = d / "logs" / "agent.jsonl"
                if jl.exists():
                    age = time.time() - jl.stat().st_mtime
                    if age > STALL_S and d.name not in stalled:
                        stalled.add(d.name); say(f"{lv} STALL {d.name}: agent log silent {int(age)} s")
                    elif age < STALL_S and d.name in stalled:
                        stalled.discard(d.name); say(f"{lv} resumed {d.name}")
            for out in (R / "dq_logs").glob("*.out"):
                t = out.read_text(errors="replace")
                if out.stat().st_mtime < T0 or out.name in tb_seen:
                    continue
                if "Traceback" in t:
                    tb_seen.add(out.name); say(f"DRIVER ERROR {out.stem}: {t.strip().splitlines()[-1][:200]}")
        # long Isaac runs
        for p in procs("isaac/bin/python"):
            parts = p.split()
            if len(parts) < 2 or not parts[1].endswith("isaac/bin/python"):
                continue  # an agent's shell wrapper that mentions the path, not an Isaac process
            pid = parts[0]
            try:
                et = int(subprocess.run(["ps", "-o", "etimes=", "-p", pid], capture_output=True, text=True).stdout.strip() or 0)
            except ValueError:
                et = 0
            if et > ISAAC_S and pid not in isaac_flag:
                isaac_flag.add(pid); say(f"ISAAC LONG pid {pid} running {et} s: {' '.join(p.split()[1:])[-150:]}")
        m = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo") if l.startswith(("MemAvailable", "MemTotal"))}
        if m["MemAvailable"] < 4e6 and not low:
            low = True; say(f"MEMORY LOW: {m['MemAvailable'] // 1024} MB available")
        elif m["MemAvailable"] > 8e6:
            low = False
    except Exception as e:  # noqa: BLE001  the watcher must keep running
        say(f"watcher error {e.__class__.__name__}: {e}")
    try:
        STATE.write_text(json.dumps({"lines": {str(k): v for k, v in seen_lines.items()}, "dead": sorted(dead),
                                     "tb": sorted(tb_seen), "isaac": sorted(isaac_flag), "stalled": sorted(stalled)}))
    except OSError:
        pass
    time.sleep(20)
