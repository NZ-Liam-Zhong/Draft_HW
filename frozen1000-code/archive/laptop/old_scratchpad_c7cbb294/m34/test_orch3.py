"""Stall-proofing test for m34_orch3 (isolated dir M34_DIR, M34_TEST=1: no bucket upload, no re-exec)."""
import json, os, subprocess, sys, time
from pathlib import Path
T = Path(os.environ["M34_DIR"]); T.mkdir(parents=True, exist_ok=True)
for f in T.glob("*"):
    if f.is_file(): f.unlink()
M = Path.home() / "rss/m34"
(T / "briefs.json").write_text((M / "briefs.json").read_text())
FAKE = "egoinfinity__TESTFAKE"
(T / "m34_queue.csv").write_text(f"scene_id,material\n{FAKE},any\n")
sys.path.insert(0, str(M)); import m34_orch3 as o
ok = {}
# 1. stuck Level 1 session: a sleeping process group registered as the scene's Level 1, started 2 min ago, no output
p = subprocess.Popen(["sleep", "99999"], start_new_session=True)
st = {"s": {FAKE: {"mated_rev": 0, "l1_rev": 0, "staged_rev": -1, "final": None}},
      "procs": {"l1": {FAKE: p.pid}, "fix": {}, "mated": {}}, "pstart": {f"l1|{FAKE}": time.time() - 120},
      "last_change": time.time() - 7200}
(T / "orch2_state.json").write_text(json.dumps(st))
st2 = o.main(once=True)
time.sleep(4)
ok["l1_killed"] = p.poll() is not None
ok["l1_requeued"] = st2["s"][FAKE]["l1_rev"] == -1 and FAKE not in st2["procs"]["l1"]
# second loop: nothing changes for 2 h while work is queued -> STALL
s2 = json.loads((T / "orch2_state.json").read_text()); s2["last_change"] = time.time() - 7200
(T / "orch2_state.json").write_text(json.dumps(s2)); o.main(once=True)
logt = (T / "orch.log").read_text()
ok["watchdog_logged"] = "WATCHDOG" in logt
ok["stall_logged"] = "STALL" in logt
hb = json.loads((T / "heartbeat.json").read_text())
ok["heartbeat"] = FAKE in hb["scenes"] and "loop_utc" in hb
# 2. stuck build: a process whose cwd is the scene's twin folder is killed by exact PID
tw = Path("/tmp") / "m34test" / f"{FAKE}__claude"; tw.mkdir(parents=True, exist_ok=True)
q = subprocess.Popen(["sleep", "99999"], cwd=str(tw), start_new_session=True)
killed = o.kill_twin_procs(FAKE); time.sleep(1)
ok["build_proc_killed"] = q.pid in killed and q.poll() is not None
# 3. starvation: the 4th launch of the same (kind, scene, rev) is refused
st3 = {"s": {FAKE: {"final": None}}, "procs": {"l1": {}, "fix": {}, "mated": {}}}
pids = [o.launch(st3, "mated", FAKE, 0, ["true"], T, T / "x.out") for _ in range(4)]
ok["starvation_cap"] = all(pids[:3]) and pids[3] is None and str(st3["s"][FAKE]["final"]).startswith("parked")
print(json.dumps(ok)); print("ALL PASS" if all(ok.values()) else "FAIL")
print("\n".join(l for l in logt.splitlines() if "WATCHDOG" in l or "STALL" in l))
