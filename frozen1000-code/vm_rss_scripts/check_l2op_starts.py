"""Re-check finished level2op results on this VM whose operation was NOT shown: probe each one's start state
(op_start.settle_check: 1 s no-motion probe, grippers parked). If the start was broken (a body moved > 20 mm or a
joint broke), move the result and its twin aside and re-queue "sid<TAB>k" in a new small dqq run.
    <rss venv python> check_l2op_starts.py [--dry-run]"""
import json, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import op_start  # noqa: E402

LIVE = Path.home() / "rss" / "robosimstudio" / "examples" / "live" / "twins"
dry = "--dry-run" in sys.argv
ts = time.strftime("%m%d%H%M")
counts = {"checked": 0, "shown": 0, "no_start_file": 0, "start_ok": 0, "start_broken": 0, "requeued": 0}
requeue, details = [], []
for rf in sorted((Path.home() / "rss" / "doab_level2op").glob("*__g*/result.json")):
    w = rf.parent
    sid, k = w.name.rsplit("__g", 1)
    r = json.loads(rf.read_text())
    counts["checked"] += 1
    if (r.get("level2op") or {}).get("pass") or str(r.get("verdict_line", "")).startswith("OPERATION SHOWN"):
        counts["shown"] += 1
        continue
    twin = LIVE / f"{sid}__level2op_g{k}"
    sg = twin / "doability" / "start_goal.json"
    if not sg.exists():
        counts["no_start_file"] += 1
        continue
    ok, info = op_start.settle_check(LIVE / f"{sid}__isaac", twin, sg)
    details.append({"result": str(w), "ok": ok, "reason": info.get("reason")})
    if ok:
        counts["start_ok"] += 1
        continue
    counts["start_broken"] += 1
    if not dry:
        w.rename(w.with_name(w.name + f".broken_start_{ts}"))
        twin.rename(twin.with_name(twin.name + f".broken_{ts}"))
        requeue.append(f"{sid}\t{k}")
if requeue:
    q = Path.home() / "rss" / f"l2op_requeue_{ts}.txt"
    q.write_text("\n".join(requeue) + "\n")
    keys = ",".join(str(p) for p in sorted((Path.home() / ".claude-rss").glob("k*.env")))
    subprocess.Popen([sys.executable, str(HERE / "dqq.py"), str(q), "--keys", keys, "--slots", str(min(2, len(requeue))),
                      "--level", "level2op", "--minutes", "25", "--port-base", "8950"],
                     stdout=open(str(q) + ".log", "w"), stderr=subprocess.STDOUT, start_new_session=True)
    counts["requeued"] = len(requeue)
print(json.dumps({"counts": counts, "details": details}, indent=1))
