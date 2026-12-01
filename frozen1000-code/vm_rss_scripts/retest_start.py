"""Rebuild and probe the level2op start state of SID group K on this VM with the current op_start.py; with
--requeue, if it now passes the settle probe and the previous result was refused / not shown, move that result and
its twin aside and run the group again in a new small dqq run.
    <rss venv python> retest_start.py SID K [--requeue]"""
import json, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import l2op_common as C  # noqa: E402

sid, k = sys.argv[1], int(sys.argv[2])
requeue = "--requeue" in sys.argv
work = Path.home() / "rss" / "doab_level2op" / f"{sid}__g{k}"
twin = C.LIVE / f"{sid}__level2op_g{k}"
if not (twin / "task.json").exists():
    twin = next(p for p in (C.LIVE / f"{sid}__level2a", C.LIVE / f"{sid}__level2", C.LIVE / f"{sid}__level1")
                if (p / "task.json").exists())
bundle = C.LIVE / f"{sid}__isaac"
goal = next((p for p in (C.LIVE / f"{sid}__level1" / "doability" / "goal.json", twin / "doability" / "level1_goal.json",
                         work / "level1_from_bucket" / "goal.json") if p.exists()), None)
if goal is None:
    goal = Path(f"/tmp/l1goal_{sid}.json")
    subprocess.run(["gcloud", "storage", "cp", f"gs://rss-frozen1000-sync/from_gcp/doability_level1/{sid}/doability/goal.json",
                    str(goal)], capture_output=True)
l2a = C.local_runs_dir(sid) or next((p for p in (work / "level2a_from_bucket", work / "level2_from_bucket") if C.l2a_runs(p)),
                                    work)
out = Path(f"/tmp/start_{sid}_g{k}.json")
r = subprocess.run([sys.executable, str(HERE / "op_start.py"), str(twin), str(bundle), str(k), str(goal), "--out", str(out),
                    "--l2a", str(l2a), "--settle-check"], capture_output=True, text=True)
meta = json.loads(out.read_text()).get("_meta", {}) if out.exists() else {}
sc = meta.get("settle_check") or {}
print(json.dumps({"scene": sid, "group": k, "ok": r.returncode == 0, "reason": sc.get("reason") or r.stderr[-300:],
                  "start_drift_mm": sc.get("start_drift_mm"), "joint_breaks": len(sc.get("joint_breaks") or []),
                  "carried": meta.get("carried_with_mates"), "mech": meta.get("mechanisms_of_moved_bodies")}))
running = subprocess.run(["pgrep", "-f", f"dq.py {sid} .*--group {k} "], capture_output=True, text=True).stdout.strip()
if requeue and r.returncode == 0 and running:
    print(f"{sid} g{k}: a session is running now; not re-queued")
elif requeue and r.returncode == 0:
    rf = work / "result.json"
    prev = json.loads(rf.read_text()) if rf.exists() else {}
    if rf.exists() and not (prev.get("level2op") or {}).get("pass"):
        ts = time.strftime("%m%d%H%M")
        if work.exists():
            work.rename(work.with_name(work.name + f".old_{ts}"))
        t = C.LIVE / f"{sid}__level2op_g{k}"
        if t.exists():
            t.rename(t.with_name(t.name + f".old_{ts}"))
        q = Path.home() / "rss" / f"l2op_requeue_{sid[-8:]}_g{k}_{ts}.txt"
        q.write_text(f"{sid}\t{k}\n")
        keys = ",".join(str(p) for p in sorted((Path.home() / ".claude-rss").glob("k*.env")))
        subprocess.Popen([sys.executable, str(HERE / "dqq.py"), str(q), "--keys", keys, "--slots", "1", "--level", "level2op",
                          "--minutes", "25", "--port-base", str(8970 + k % 20)], stdout=open(str(q) + ".log", "w"),
                         stderr=subprocess.STDOUT, start_new_session=True)
        print(f"requeued {sid} g{k} ({q.name})")
