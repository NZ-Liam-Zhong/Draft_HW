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
sys.path.insert(0, str(Path(__file__).resolve().parent)); import m34_orch3 as o  # the copy next to this test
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
# 4. stale Level 1 twin copy (egoinfinity__07fba252): L1 must never use a twins/<sid>__level1 copy older than or
#    different from the current twin. Fake R/TWINS tree; real main() loop up to the Level 1 launch, with stub
#    stage_m34.py / dq.py that record the task.json the Level 1 run would see.
import shutil as _sh
sys.path.insert(0, str(Path.home() / "rss/rss_real2sim_pipeline/runner"))
import runner as _runner  # noqa: F401  (cost() imports it from the real tree)
FR = Path("/tmp/m34test/R"); _sh.rmtree(FR, ignore_errors=True)
FT = FR / "robosimstudio/examples/live/twins"; cur = FT / f"{FAKE}__claude"; cur.mkdir(parents=True)
(cur / "scene.py").write_text("# scene v2\n")
(cur / "task.json").write_text(json.dumps({"success": {"checks": [{"measure": "height", "op": ">=", "value": -0.005}]}}))
ib = FR / "results" / f"{FAKE}__claude" / "isaac"; ib.mkdir(parents=True); (ib / "isaac_check.json").write_text('{"v": 2}')
(FR / "results" / f"{FAKE}__claude" / "status.json").write_text(json.dumps({"isaac": {"isaac_check_ok": True}, "m34_repairs": [{}, {}]}))
old_l1 = FT / f"{FAKE}__level1"; old_l1.mkdir(); (old_l1 / "scene.py").write_text("# scene v1\n")
(old_l1 / "task.json").write_text(json.dumps({"success": {"checks": [{"measure": "height", "op": ">=", "value": 0.745}]}}))
(FT / f"{FAKE}__isaac").mkdir(); (FT / f"{FAKE}__isaac" / "isaac_check.json").write_text('{"v": 1}')
o.R, o.TWINS = FR, FT
ok["stale_copy_detected"] = o.l1_twin_check(FAKE) is not None
os.utime(old_l1 / "task.json", (1, 1)); _sh.copy(cur / "task.json", old_l1 / "task.json")  # same bytes, newer
os.utime(old_l1 / "task.json", (1, 1))                                                    # ...then made older
ok["older_copy_detected"] = o.l1_twin_check(FAKE) is not None
(T / "stage_m34.py").write_text("import sys\n")
(FR / "dq.py").write_text(
    "import json, sys\nfrom pathlib import Path\n"
    f"t = Path({str(FT)!r}) / (sys.argv[1] + '__level1')\n"
    f"Path({str(T)!r}, 'dq_saw.json').write_text(json.dumps({{'task': (t / 'task.json').read_text(), "
    f"'isaac': (Path({str(FT)!r}) / (sys.argv[1] + '__isaac') / 'isaac_check.json').read_text(), 'scene': (t / 'scene.py').read_text()}}))\n")
(T / "mated" / FAKE).mkdir(parents=True, exist_ok=True); (T / "mated" / FAKE / "mated_check.json").write_text('{"passed": true}')
(T / "orch2_state.json").write_text(json.dumps({"s": {FAKE: {"mated_rev": 2, "l1_rev": -1, "staged_rev": -1, "final": None}},
                                                "procs": {"l1": {}, "fix": {}, "mated": {}}, "last_change": time.time()}))
o.main(once=True)
for _ in range(50):
    if (T / "dq_saw.json").exists():
        break
    time.sleep(0.2)
saw = json.loads((T / "dq_saw.json").read_text()) if (T / "dq_saw.json").exists() else {}
ok["l1_launch_uses_current_twin"] = (saw.get("task") == (cur / "task.json").read_text() and saw.get("isaac") == '{"v": 2}'
                                     and saw.get("scene") == "# scene v2\n" and o.l1_twin_check(FAKE) is None)
# a Level 1 result scored on a copy that no longer matches the current twin is discarded, never staged
(FR / "doab_level1" / FAKE).mkdir(parents=True); (FR / "doab_level1" / FAKE / "result.json").write_text('{"verdict_line": "CHECK DEFECT"}')
(cur / "task.json").write_text(json.dumps({"success": {"checks": [{"measure": "height", "op": ">=", "value": 0.0}]}}))
s4 = json.loads((T / "orch2_state.json").read_text()); s4["procs"]["l1"] = {}
(T / "orch2_state.json").write_text(json.dumps(s4)); st4 = o.main(once=True)
ok["stale_result_discarded"] = (st4["s"][FAKE]["l1_rev"] == -1 and not (FR / "doab_level1" / FAKE).exists()
                                and not str(st4["s"][FAKE].get("final") or "").startswith("not staged"))
# path-only differences (twin_info.json names the copy's own folder) and reports are not a stale copy
(cur / "twin_info.json").write_text(json.dumps({"asset": f"{FT}/{FAKE}__claude/assets/a.usda"}))
(cur / "REPORT.md").write_text("v2")
o.refresh_l1_twin(FAKE)
(FT / f"{FAKE}__level1" / "twin_info.json").write_text(json.dumps({"asset": f"/tmp/rs_1800/{FAKE}/twin/assets/a.usda"}))
(FT / f"{FAKE}__level1" / "REPORT.md").write_text("v1")
(FT / f"{FAKE}__level1" / "twin_info.json").write_text(json.dumps({"asset": "x", "pose_map": {"a": ["/root/a"]}}))  # tooling adds pose_map
ok["path_only_diff_not_stale"] = o.l1_twin_check(FAKE) is None
# a result already acted on (staged at this rev) is never discarded by the stale check
(FR / "doab_level1" / FAKE).mkdir(parents=True, exist_ok=True); (FR / "doab_level1" / FAKE / "result.json").write_text('{"verdict_line": "GOAL VALID"}')
(cur / "task.json").write_text(json.dumps({"success": {"checks": []}}))
(T / "orch2_state.json").write_text(json.dumps({"s": {FAKE: {"mated_rev": 2, "l1_rev": 2, "staged_rev": 2, "final": "staged: GOAL VALID"}},
                                                "procs": {"l1": {}, "fix": {}, "mated": {}}, "last_change": time.time()}))
st5 = o.main(once=True)
ok["consumed_result_kept"] = st5["s"][FAKE]["l1_rev"] == 2 and (FR / "doab_level1" / FAKE / "result.json").exists()
print(json.dumps(ok)); print("ALL PASS" if all(ok.values()) else "FAIL")
print("\n".join(l for l in logt.splitlines() if "WATCHDOG" in l or "STALL" in l))
