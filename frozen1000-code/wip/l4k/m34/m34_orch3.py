"""Missing-34 rebuild orchestrator v3 (2026-11-13): v2 + stall-proofing (user decision 2026-11-12).
Every LOOP_S:
  feeder    release held jobs (sources/<sid>/job.json.hold -> job.json) while builds + repairs < MAX_SESS
  mated     after every build/repair that passed Isaac: mated_check.py (screen; recorded in VERIFY)
  level1    then dq.py level1 (<= L1_SLOTS); band scenes first get the encircles check
  repair    Level 1 not GOAL VALID -> m34_fix.py (<= MAX_REPAIRS per scene, rollback if it breaks Isaac)
  stage     GOAL VALID (+ encircles for band scenes) -> rebuilt_missing/<frozen_id>/ + VERIFY.json
Stall-proofing:
  a. session watchdog: every running session (runner build, repair, Level 1, mated) past its expected time with no
     new output for QUIET_S is killed by exact PID (its process group / its twin's processes), the attempt is marked
     failed and the scene requeued (Level 1 / mated / repair relaunch; a build ends in the runner's failure path).
     More than MAX_KILLS kills of one kind for one scene -> HUMAN_REVIEW and the scene is parked.
  b. run watchdog: no scene stage change for RUN_STALL_S while work is queued -> log STALL + slot dump, heartbeat,
     then re-exec itself (state reloaded from disk; running sessions are adopted by PID).
  c. starvation: a launch is counted per (kind, scene, rev); more than MAX_LAUNCH launches without its result being
     consumed -> parked + HUMAN_REVIEW. Results are consumed at the top of the loop, before anything is scheduled.
  d. heartbeat: ~/rss/m34/heartbeat.json every loop (+ gs://rss-frozen1000-sync/from_gcp/m34/heartbeat_<host>.json):
     loop time, budget, slots, per-scene stage and age.
Assignment: if ~/rss/m34/assigned.txt exists, only those scene ids are handled on this VM (static two-VM split).
"""
import csv, json, os, re, shutil, signal, socket, subprocess, sys, time
from pathlib import Path

H = Path.home(); M = Path(os.environ.get("M34_DIR", H / "rss/m34")); R = H / "rss"
PY = str(R / "robosimstudio/.venv/bin/python")
KEYS = [str(H / ".claude-rss/k1.env"), str(H / ".claude-rss/k2.env")]
BUDGET = 600.0; MAX_SESS = 2; L1_SLOTS = 2; MATED_SLOTS = 1; MAX_REPAIRS = 2
LOOP_S = int(os.environ.get("M34_LOOP_S", 120))
EXPECT = {"build": 2 * 3600, "fix": 90 * 60, "l1": 45 * 60, "mated": 30 * 60, "film": 50 * 60}
QUIET_S = int(os.environ.get("M34_QUIET_S", 15 * 60))
RUN_STALL_S = int(os.environ.get("M34_RUN_STALL_S", 3600))
MAX_KILLS = 2; MAX_LAUNCH = 3
if os.environ.get("M34_TEST_EXPECT_S"):
    EXPECT = {k: int(os.environ["M34_TEST_EXPECT_S"]) for k in EXPECT}
ST = M / "orch2_state.json"
DEFECT = ("SCENE DEFECT", "CHECK DEFECT")
HOST = socket.gethostname()
TWINS = R / "robosimstudio/examples/live/twins"


def now():
    return time.time()


def log(m):
    with open(M / "orch.log", "a") as f:
        f.write(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + m + "\n")


def alive(pid):
    try:
        os.kill(int(pid), 0)
    except (ProcessLookupError, PermissionError, ValueError):
        return False
    try:  # a zombie child counts as finished
        return Path(f"/proc/{pid}/stat").read_text().split(")")[-1].split()[0] != "Z"
    except OSError:
        return False


def status(sid):
    f = R / "results" / f"{sid}__claude" / "status.json"
    try:
        return json.loads(f.read_text()) if f.exists() else None
    except Exception:
        return None


def l1_result(sid):
    f = R / "doab_level1" / sid / "result.json"
    try:
        return json.loads(f.read_text()) if f.exists() else None
    except Exception:
        return None


def l1_text(sid):
    for p in ("out/doability/DOABILITY_L1.md", "out/DOABILITY.md", "out/doability/DOABILITY.md"):
        f = R / "doab_level1" / sid / p
        if f.exists():
            return f.read_text(errors="replace")[:3500]
    return ""


# ---------------------------------------------------------------- Level 1 twin copy (stale-twin fix 2026-11-13)
# dq.py reuses twins/<sid>__level1 and twins/<sid>__isaac when they exist, so after a repair Level 1 used to score the
# OLD task.json / scene / Isaac bundle (egoinfinity__07fba252: stale height check -> false CHECK DEFECT). The
# orchestrator now rebuilds both copies from the current twin and Isaac bundle before every Level 1 launch, and
# refuses a Level 1 result whose copy no longer matches the current twin.
L1_IGNORE = ("run", "doability", "__pycache__", ".page_port", "DOABILITY.md")


def _files(root, skip_top=()):
    out = {}
    for f in root.rglob("*"):
        rel = f.relative_to(root)
        if rel.parts[0] in skip_top or "__pycache__" in rel.parts or f.suffix == ".pyc" or not f.is_file():
            continue
        out[str(rel)] = f
    return out


def _norm(b):
    """File bytes with machine/copy-specific absolute twin paths normalised (as dq.py's change check does): a copy
    whose twin_info.json names twins/<sid>__level1/ (or a /tmp/.../twin/ build path) is not a different twin."""
    b = re.sub(rb"/[^\s\"'@]*?/twins/[^/\s\"'@]+/", b"TWIN/", b)
    return re.sub(rb"/[^\s\"'@]*?/twin/", b"TWIN/", b)


def l1_twin_check(sid):
    """None if twins/<sid>__level1 and twins/<sid>__isaac match the current rebuilt twin and its Isaac bundle
    (every current file present with the same bytes, task.json not older); else the reason."""
    cur, cp = TWINS / f"{sid}__claude", TWINS / f"{sid}__level1"
    ib, ic = R / "results" / f"{sid}__claude" / "isaac", TWINS / f"{sid}__isaac"
    if not (cp / "task.json").exists():
        return "no Level 1 twin copy"
    if not (cur / "task.json").exists():
        return "no current twin task.json"
    if (cp / "task.json").read_bytes() != (cur / "task.json").read_bytes():
        return "Level 1 copy's task.json differs from the current twin's"
    if (cp / "task.json").stat().st_mtime < (cur / "task.json").stat().st_mtime - 1:
        return "Level 1 copy's task.json is older than the current twin's"
    for src, dst, skip in ((cur, cp, L1_IGNORE), (ib, ic, ())):
        if not src.exists():
            continue
        for rel, f in _files(src, skip).items():
            g = dst / rel
            if rel.endswith(".md") or rel == "twin_info.json":
                continue  # reports are not read by Level 1; twin_info.json is regenerated by the Isaac tooling (pose_map)
            if not g.is_file() or (g.read_bytes() != f.read_bytes() and _norm(g.read_bytes()) != _norm(f.read_bytes())):
                return f"{dst.name}/{rel} differs from the current {'twin' if src is cur else 'Isaac bundle'}"
    return None


def refresh_l1_twin(sid):
    """Rebuild twins/<sid>__level1 and twins/<sid>__isaac from the current twin and Isaac bundle (old copies are kept
    under m34/bak/stale_l1/); raise if the fresh copy does not check out."""
    stale = M / "bak" / "stale_l1"; stale.mkdir(parents=True, exist_ok=True); ts = int(time.time())
    for name in (f"{sid}__level1", f"{sid}__isaac"):
        d = TWINS / name
        if d.exists() or d.is_symlink():
            shutil.move(str(d), str(stale / f"{name}.{ts}"))
    shutil.copytree(TWINS / f"{sid}__claude", TWINS / f"{sid}__level1", symlinks=True,
                    ignore=shutil.ignore_patterns("run", "__pycache__", "*.pyc", ".page_port", "doability", "DOABILITY.md"))
    ib = R / "results" / f"{sid}__claude" / "isaac"
    if ib.exists():
        shutil.copytree(ib, TWINS / f"{sid}__isaac")
    why = l1_twin_check(sid)
    if why:
        raise RuntimeError(f"Level 1 twin refresh did not take: {why}")


def cost(ids):
    sys.path.insert(0, str(R / "rss_real2sim_pipeline/runner"))
    import runner as _r
    b = 0.0
    for i in ids:
        jl = R / "runner/logs" / f"egoinfinity__{i}__claude" / "agent.jsonl"
        if jl.exists():
            try:
                b += (_r.claude_usage_total(jl) or {}).get("cost_usd") or 0
            except Exception:
                pass
    l1 = 0.0
    for d in (R / "doab_level1").glob("egoinfinity__*"):
        base = d.name.split("__", 1)[1].split(".prev")[0].split(".old")[0].split(".killed")[0]
        if base in ids and (d / "result.json").exists():
            try:
                l1 += sum(r.get("cost_usd") or 0 for r in json.loads((d / "result.json").read_text()).get("agent_runs") or [])
            except Exception:
                pass
    return round(b, 2), round(l1, 2)


def review(st, sid, category, question, options, rec):
    key = f"{sid}|{category}"
    if key in st.setdefault("reviewed", []):
        return
    st["reviewed"].append(key)
    with open(M / "human_review_pending.jsonl", "a") as f:
        f.write(json.dumps({"added_utc": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()), "scene_id": sid,
                            "category": category, "question": question, "options": options,
                            "recommendation": rec, "agent": f"missing-34 rebuild agent ({HOST})", "status": "open"}) + "\n")
    log(f"{sid}: HUMAN REVIEW queued ({category})")


def report_excerpt(sid, key="MECHANISM NOT MODELLED"):
    try:
        t = (TWINS / f"{sid}__claude" / "REPORT.md").read_text(errors="replace")
    except OSError:
        return ""
    i = t.upper().find(key)
    return t[i:i + 600].replace("\n", " ") if i >= 0 else ""


def add_encircles(sid):
    tj = TWINS / f"{sid}__claude" / "task.json"
    d = json.loads(tj.read_text())
    checks = (d.get("success") or {}).get("checks") or []
    if any(c.get("measure") == "encircles" for c in checks):
        return "present"
    cand = [c for c in checks if c.get("measure") == "distance" and "band" in str((c.get("args") or {}).get("a", "")).lower()
            and isinstance((c.get("args") or {}).get("b"), str)]
    cand.sort(key=lambda c: c.get("holds_at_start") is not False)
    if not cand:
        return None
    a, b = cand[0]["args"]["a"], cand[0]["args"]["b"]
    checks.append({"measure": "encircles", "args": {"a": a, "b": b, "axis": "auto"}, "op": ">=", "value": 0.9,
                   "hold_s": 1.0, "holds_at_start": False,
                   "note": "added 2026-11-13 (missing-34 agent): the band winds round the stack (isaac_doab encircles, RSS rod.band loop_winding)"})
    shutil.copy(tj, tj.with_name("task.json.pre_encircles"))
    tj.write_text(json.dumps(d, indent=2, ensure_ascii=False))
    return f"added encircles(a={a}, b={b}, axis=auto) >= 0.9"


# ---------------------------------------------------------------- session activity / killing (exact PIDs only)
def newest_mtime(paths):
    t = 0.0
    for p in paths:
        p = Path(p)
        try:
            if p.is_dir():
                for q in p.rglob("*"):
                    try:
                        t = max(t, q.stat().st_mtime)
                    except OSError:
                        pass
            elif p.exists():
                t = max(t, p.stat().st_mtime)
        except OSError:
            pass
    return t


def activity_paths(kind, sid):
    if kind == "build" or kind == "fix":
        return [R / "runner/logs" / f"{sid}__claude", R / "results" / f"{sid}__claude", M / f"fix_{sid}_r1.out",
                M / f"fix_{sid}_r2.out"]
    if kind == "l1":
        return [R / "doab_level1" / sid / "logs", TWINS / f"{sid}__level1" / "doability"]
    if kind == "film":
        return [R / "runner/logs" / f"{sid}__claude" / "film", R / "results" / f"{sid}__claude" / "isaac.film", M / f"film_{sid}.out"]
    return [M / "mated" / sid, M / f"mated_{sid}.out"]


def my_ancestors():
    out, p = set(), os.getpid()
    while p > 1:
        out.add(p)
        try:
            p = int(Path(f"/proc/{p}/stat").read_text().split(")")[-1].split()[1])
        except Exception:
            break
    return out


def kill_group(pid):
    """A session started with start_new_session=True: kill its whole process group (pgid == pid)."""
    try:
        os.killpg(int(pid), signal.SIGTERM); time.sleep(3); os.killpg(int(pid), signal.SIGKILL)
    except ProcessLookupError:
        pass
    except Exception as exc:  # noqa: BLE001
        log(f"killpg {pid}: {exc}")


def kill_twin_procs(sid):
    """A runner build: every process of this user whose cwd is the twin or whose command line names the twin's
    results/twin folder (agent, page, export, Isaac check). Exact PIDs from /proc; never this orchestrator or its
    ancestors (ssh shells) and never the runner itself. Returns the PIDs killed."""
    mine = my_ancestors(); uid = os.getuid(); killed = []
    tag = f"{sid}__claude"
    for d in Path("/proc").iterdir():
        if not d.name.isdigit() or int(d.name) in mine:
            continue
        try:
            if d.stat().st_uid != uid:
                continue
            cmd = (d / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
            cwd = os.readlink(d / "cwd")
        except Exception:
            continue
        if "runner.py --queue" in cmd or "m34_orch" in cmd:
            continue
        if cwd.endswith(tag) or f"/{tag}/" in cwd + "/" or f"/{tag}" in cmd:
            try:
                os.kill(int(d.name), signal.SIGKILL); killed.append(int(d.name))
            except Exception:
                pass
    return killed


def build_start(sid):
    """When the runner started this scene's current build (runner.out 'build with claude' line), else the results dir."""
    t = None
    try:
        for line in open(M / "runner.out", errors="replace"):
            if f"{sid}__claude:" in line and (" build with " in line or " fresh with " in line or " repair with " in line):
                t = line.split()[0]
    except OSError:
        pass
    if t:
        try:
            return time.mktime(time.strptime(t[:19], "%Y-%m-%dT%H:%M:%S")) - time.timezone
        except Exception:
            pass
    d = R / "results" / f"{sid}__claude"
    return d.stat().st_mtime if d.exists() else now()


def watchdog(st, P, building, test_now=None):
    """(a) kill sessions past their expected time with no new output for QUIET_S; mark + requeue. Returns events."""
    t = test_now or now(); ev = []
    sessions = [("build", s, None) for s in building] + [(k, s, p) for k in ("fix", "l1", "mated", "film") for s, p in P[k].items()]
    for kind, sid, pid in sessions:
        S = st["s"].setdefault(sid, {"mated_rev": -1, "l1_rev": -1, "staged_rev": -1, "final": None})
        started = build_start(sid) if kind == "build" else st.setdefault("pstart", {}).get(f"{kind}|{sid}", t)
        quiet = t - max(newest_mtime(activity_paths(kind, sid)), started)
        if t - started <= EXPECT[kind] or quiet <= QUIET_S:
            continue
        nk = st.setdefault("kills", {}).get(f"{kind}|{sid}", 0) + 1
        st["kills"][f"{kind}|{sid}"] = nk
        if kind == "build":
            killed = kill_twin_procs(sid)
        else:
            kill_group(pid); killed = [pid]; P[kind].pop(sid, None)
        msg = (f"WATCHDOG {sid}: {kind} session stalled ({int((t - started) / 60)} min running, {int(quiet / 60)} min "
               f"without output); killed PIDs {killed}; kill #{nk}")
        if kind == "l1":
            d = R / "doab_level1" / sid
            if d.exists():
                d.rename(d.with_name(f"{sid}.killed{int(t)}"))
            S["l1_rev"] = -1; msg += "; Level 1 requeued"
        elif kind == "mated":
            S.pop("mated_pending_rev", None); msg += "; mated check requeued"
        elif kind == "film":
            S.pop("film_pending_rev", None); msg += "; film export requeued"
        elif kind == "fix":
            msg += "; repair requeued (same rev)"
        else:
            msg += "; the runner records the build as failed and runs its retry ladder"
        log(msg); ev.append(msg)
        if nk > MAX_KILLS:
            S["final"] = f"parked: {kind} stalled {nk} times"
            review(st, sid, f"{kind} keeps stalling",
                   f"The {kind} session for this scene stalled {nk} times (no output past its expected time) and was killed each time.",
                   "retry later / investigate the scene / exclude", "investigate the twin's page and export logs")
        st["last_change"] = t
    return ev


def launch(st, kind, sid, rev, cmd, cwd, out):
    """(c) count launches per (kind, scene, rev); refuse past MAX_LAUNCH (the result was never consumed)."""
    key = f"{kind}|{sid}|{rev}"
    n = st.setdefault("launches", {}).get(key, 0)
    if n >= MAX_LAUNCH:
        S = st["s"][sid]
        if not str(S.get("final") or "").startswith("parked"):
            S["final"] = f"parked: {kind} launched {n} times for rev {rev} without a consumed result"
            log(f"STARVATION {sid}: {S['final']}")
            review(st, sid, f"{kind} result never consumed",
                   f"{kind} was launched {n} times for repair rev {rev} and its result was never read.",
                   "investigate the orchestrator / the check's output", "investigate (orchestrator bug or a check that never writes its result)")
        return None
    st["launches"][key] = n + 1
    p = subprocess.Popen(cmd, cwd=str(cwd), start_new_session=True, stdout=open(out, "w"), stderr=subprocess.STDOUT)
    st.setdefault("pstart", {})[f"{kind}|{sid}"] = now()
    return p.pid


def stage_of(sid, S, s, P):
    if S.get("final"):
        return "final: " + str(S["final"])[:60]
    for k in ("fix", "l1", "mated", "film"):
        if sid in P[k]:
            return k
    if s is None:
        if (R / "results" / f"{sid}__claude").exists():
            return "build"
        return "held" if (R / "sources" / sid / "job.json.hold").exists() else "queued" if (R / "sources" / sid / "job.json").exists() else "no source"
    return f"waiting (rev {len(s.get('m34_repairs') or [])}, mated_rev {S.get('mated_rev')}, l1_rev {S.get('l1_rev')})"


def heartbeat(st, P, order, b, l1c, stop):
    rows = {}
    for sid in order:
        S = st["s"].get(sid, {}); stg = stage_of(sid, S, status(sid), P)
        rec = st.setdefault("stage", {}).get(sid)
        if not rec or rec[0] != stg:
            st["stage"][sid] = [stg, now()]; st["last_change"] = now()
        rows[sid] = {"stage": stg, "age_min": round((now() - st["stage"][sid][1]) / 60, 1)}
    hb = {"host": HOST, "loop_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "pid": os.getpid(),
          "spend_usd": {"build_and_repair": b, "level1": l1c, "total": round(b + l1c, 2), "budget": BUDGET},
          "stop": stop, "caps": {"builds+repairs": MAX_SESS, "level1": L1_SLOTS, "mated": MATED_SLOTS},
          "slots": {k: dict(v) for k, v in P.items()},
          "minutes_since_any_stage_change": round((now() - st.get("last_change", now())) / 60, 1), "scenes": rows}
    (M / "heartbeat.json").write_text(json.dumps(hb, indent=1))
    if not os.environ.get("M34_TEST"):
        subprocess.Popen(["timeout", "60", "gsutil", "-q", "cp", str(M / "heartbeat.json"),
                          f"gs://rss-frozen1000-sync/from_gcp/m34/heartbeat_{HOST}.json"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return hb


def run_watchdog(st, P, order, hb, test_now=None):
    """(b) nothing changed stage for RUN_STALL_S while work is queued -> STALL + self re-exec."""
    t = test_now or now()
    queued = any(not str((st["s"].get(s) or {}).get("final") or "") for s in order)
    if not queued or t - st.get("last_change", t) <= RUN_STALL_S:
        return False
    log("STALL: no scene changed stage for %d min; slots %s; stages %s" % (
        (t - st["last_change"]) / 60, json.dumps(hb["slots"]), json.dumps({k[13:21]: v["stage"] for k, v in hb["scenes"].items()})))
    st["last_change"] = t
    return True


# ---------------------------------------------------------------- main loop
def main(once=False):
    br = json.loads((M / "briefs.json").read_text())
    st = json.loads(ST.read_text()) if ST.exists() else {"s": {}, "procs": {"l1": {}, "fix": {}, "mated": {}}}
    st.setdefault("last_change", now())
    ids = [k for k in br if k != "0ebed0ea016d4819a9b14222c9d2e3db"]
    assigned = None
    if (M / "assigned.txt").exists():
        assigned = {l.strip() for l in open(M / "assigned.txt") if l.strip()}
    st["ids"] = ids
    k = int(st.get("k", 0))
    while True:
        try:  # reap finished children (they would linger as zombies)
            while os.waitpid(-1, os.WNOHANG)[0]:
                pass
        except ChildProcessError:
            pass
        st["procs"].setdefault("film", {})
        for kind in st["procs"]:
            st["procs"][kind] = {s: p for s, p in st["procs"][kind].items() if alive(p)}
        P = st["procs"]
        b, l1c = cost(ids)
        (M / "cost.json").write_text(json.dumps({"build_and_repair_usd": b, "level1_usd": l1c, "total_usd": round(b + l1c, 2),
                                                 "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}))
        stop = (M / "STOP").exists() or b + l1c > BUDGET
        order = [r["scene_id"] for r in csv.DictReader(open(M / "m34_queue.csv"))]
        if assigned is not None:
            order = [s for s in order if s in assigned or s.split("__", 1)[1] in assigned]
        building = [s for s in order if (R / "results" / f"{s}__claude").exists() and status(s) is None]
        # ---- (c) consume every finished result FIRST, before anything is scheduled
        for sid, S in st["s"].items():
            if sid not in P["mated"] and "mated_pending_rev" in S and (M / "mated" / sid / "mated_check.json").exists() \
                    and (M / "mated" / sid / "mated_check.json").stat().st_mtime >= S.get("mated_launched_at", 0) - 5:
                S["mated_rev"] = S.pop("mated_pending_rev")
                log(f"{sid}: mated {json.loads((M / 'mated' / sid / 'mated_check.json').read_text()).get('passed')}")
            elif sid not in P["mated"] and "mated_pending_rev" in S:
                S.pop("mated_pending_rev")  # finished without a result: relaunch (counted by launch())
        for sid, S in st["s"].items():
            ff = M / "film" / f"{sid}.json"
            if sid not in P["film"] and "film_pending_rev" in S:
                if ff.exists() and ff.stat().st_mtime >= S.get("film_launched_at", 0) - 5:
                    fr = json.loads(ff.read_text()); S["film_rev"] = S.pop("film_pending_rev"); S["film_ok"] = bool(fr.get("ok"))
                    S["film_why"] = fr.get("why"); log(f"{sid}: film soft-contact export {'PASS' if fr.get('ok') else 'FAIL'}: {str(fr.get('why'))[:120]}")
                else:
                    S.pop("film_pending_rev")  # finished without a result: relaunch (counted by launch())
        # ---- (a) session watchdog
        watchdog(st, P, building)
        # ---- per finished scene
        for sid in order:
            S = st["s"].setdefault(sid, {"mated_rev": -1, "l1_rev": -1, "staged_rev": -1, "final": None})
            s = status(sid)
            if s is None or sid in P["fix"] or sid in P["mated"] or sid in P["l1"] or sid in P["film"]:
                continue
            if str(S.get("final") or "").startswith(("parked", "staged", "not staged")) and S.get("final_rev") == len(s.get("m34_repairs") or []):
                continue
            rev = len(s.get("m34_repairs") or [])
            ex = report_excerpt(sid)
            if ex:
                review(st, sid, "mechanism not modelled",
                       f"The rebuild agent reports the task's mechanism cannot be modelled with the current library: {ex[:400]}",
                       "accept with this mechanism voter-only / extend the library (new mechanism) / exclude scene",
                       "extend the library for this mechanism kind if more scenes need it; until then keep the scene flagged")
            if S.get("restore_check_rev") != rev and rev and not (s.get("isaac") or {}).get("isaac_check_ok"):
                bak = M / "bak" / f"{sid}__claude.r{rev}"
                twin = TWINS / f"{sid}__claude"; res = R / "results" / f"{sid}__claude"
                if bak.exists():
                    shutil.rmtree(twin, ignore_errors=True)
                    shutil.copytree(bak / "twin", twin, symlinks=True)
                    shutil.rmtree(res / "isaac", ignore_errors=True); shutil.copytree(bak / "isaac", res / "isaac")
                    s["isaac"] = dict(s["isaac"], isaac_check_ok=True, rolled_back_from_repair=rev)
                    (res / "status.json").write_text(json.dumps(s, indent=2, ensure_ascii=False))
                    log(f"{sid}: repair {rev} broke the Isaac gates; rolled back to before it")
                S["restore_check_rev"] = rev
                S["mated_rev"] = -1
            if br.get(sid.split("__", 1)[1], {}).get("kind") == "band" and (M / "ENCIRCLES_READY").exists() and not S.get("enc"):
                try:
                    note = add_encircles(sid)
                except Exception as exc:  # noqa: BLE001
                    note = None; log(f"{sid}: encircles add failed: {exc}")
                if note:
                    S["enc"] = note; log(f"{sid}: {note}")
                    if note != "present" and S.get("l1_rev", -1) >= 0:
                        S["l1_rev"] = -1
                else:
                    S["enc"] = "underivable"
                    review(st, sid, "encircles check not derivable",
                           "Band scene: could not find the task band / stack pair in task.json to add the encircles check.",
                           "add it by hand / exclude", "add by hand from REPORT.md's band and stack names")
            if not (s.get("isaac") or {}).get("isaac_check_ok"):
                if not S.get("final"):
                    S["final"] = "isaac_fail"; S["final_rev"] = rev
                atts = [(a.get("mode"), (a.get("verdict") or {}).get("class"), (a.get("verdict") or {}).get("why")) for a in s.get("attempts") or []]
                review(st, sid, "rebuild fails Isaac after retries",
                       f"RSS rebuild still fails the Isaac rest check after the runner's repair/fresh retries: {json.dumps(atts)[:500]}",
                       "one more targeted fix by an agent / rebuild with a different agent / exclude scene",
                       "one more targeted fix: the attempts' failure reports name the bodies that move")
                continue
            if br.get(sid.split("__", 1)[1], {}).get("film"):
                if S.get("film_rev") != rev:
                    if not P["film"] and "film_pending_rev" not in S:
                        pid = launch(st, "film", sid, rev, [PY, str(M / "film_export.py"), sid], M, M / f"film_{sid}.out")
                        if pid:
                            P["film"][sid] = pid; S["film_pending_rev"] = rev; S["film_launched_at"] = now()
                            log(f"{sid}: film soft-contact export (rev {rev})")
                    continue
                if not S.get("film_ok"):
                    if rev < MAX_REPAIRS:
                        if len(building) + len(P["fix"]) < MAX_SESS and not stop:
                            rep = M / "mated" / sid / f"repair_report_r{rev + 1}.txt"; rep.parent.mkdir(parents=True, exist_ok=True)
                            rep.write_text("The delivery export uses the FILM SOFT-CONTACT settings (rigid bodies uncapped near film, light "
                                           "bodies in piles of 5+ capped 0.2 m/s, folded sheets keep their rest crease) and that export "
                                           f"FAILS the Isaac rest check: {S.get('film_why')}. Fix the start state (about 1 mm between film "
                                           "and anything resting in or on it; no item interpenetrating a bag) without changing what things are.\n")
                            pid = launch(st, "fix", sid, rev, [PY, str(M / "m34_fix.py"), sid, KEYS[k % 2], str(8740 + (k % 10)), str(rep)],
                                         M, M / f"fix_{sid}_r{rev + 1}.out")
                            if pid:
                                k += 1; P["fix"][sid] = pid; log(f"{sid}: repair {rev + 1} started (film export fails Isaac)")
                    elif not S.get("final"):
                        S["final"] = "film export fails Isaac after repairs"; S["final_rev"] = rev
                        review(st, sid, "film export fails Isaac after 2 repairs",
                               f"The rebuild passes Isaac with the standard exporter but not with the film soft-contact export: {S.get('film_why')}",
                               "another targeted fix / accept with the standard export / exclude", "another targeted fix of the film start state")
                    continue
            if S["mated_rev"] != rev:
                if len(P["mated"]) < MATED_SLOTS and "mated_pending_rev" not in S:
                    pid = launch(st, "mated", sid, rev, ["python3", str(M / "mated_check.py"), sid], M, M / f"mated_{sid}.out")
                    if pid:
                        P["mated"][sid] = pid; S["mated_pending_rev"] = rev; S["mated_launched_at"] = now()
                        log(f"{sid}: mated check (rev {rev})")
                continue
            try:
                m = json.loads((M / "mated" / sid / "mated_check.json").read_text())
            except Exception:
                S["mated_rev"] = -1; continue
            l1 = l1_result(sid)
            if S["l1_rev"] != rev:
                if len(P["l1"]) < L1_SLOTS and not stop:
                    old = R / "doab_level1" / sid
                    if old.exists():
                        old.rename(old.with_name(f"{sid}.prev{int(time.time())}"))
                    try:
                        refresh_l1_twin(sid)  # never reuse an older twins/<sid>__level1 copy (stale-twin fix)
                        subprocess.run([PY, str(M / "stage_m34.py"), "push_l1", sid], check=True, capture_output=True, timeout=1800)
                        pid = launch(st, "l1", sid, rev, [PY, str(R / "dq.py"), sid, "--key", KEYS[k % 2], "--port",
                                                          str(8800 + (k % 20)), "--minutes", "30", "--level", "level1",
                                                          "--agent", "claude"], R, M / f"l1_{sid}_r{rev}.out")
                        if pid:
                            k += 1; P["l1"][sid] = pid; S["l1_rev"] = rev
                            log(f"{sid}: level1 start (rev {rev}; mated {m.get('passed')})")
                    except Exception as exc:  # noqa: BLE001
                        log(f"{sid}: push/level1 failed: {exc}")
                continue
            if not l1:
                S["l1_rev"] = -1  # Level 1 finished without a result: relaunch (counted by launch())
                continue
            why = None if (S.get("final") and S.get("staged_rev") == rev) else l1_twin_check(sid)  # consumed results stay
            if why:  # this Level 1 scored a copy that is not the current twin: discard it and run again
                d = R / "doab_level1" / sid
                d.rename(d.with_name(f"{sid}.prev{int(time.time())}"))
                S["l1_rev"] = -1; log(f"{sid}: Level 1 result discarded (stale twin copy: {why}); relaunch")
                continue
            vl = str(l1.get("verdict_line", "")).upper()
            good = vl.startswith("GOAL VALID")
            if not good and rev < MAX_REPAIRS:
                if S.get("fix_wait_logged") != rev:
                    S["fix_wait_logged"] = rev; log(f"{sid}: needs repair (L1 {vl[:40]}; mated {m.get('passed')})")
                if len(building) + len(P["fix"]) < MAX_SESS and not stop:
                    rep = M / "mated" / sid / f"repair_report_r{rev + 1}.txt"
                    rep.parent.mkdir(parents=True, exist_ok=True)
                    txt = "Level 1 (goal state in Isaac) report:\n" + l1_text(sid) + "\n\n"
                    if not m.get("passed") and not m.get("skipped"):
                        txt += ("Also: Isaac mated-state self-check: with every joined mechanism set (part at `mated`) and "
                                f"nothing holding it, after 1.5 s: {m.get('why')}\n")
                    rep.write_text(txt)
                    pid = launch(st, "fix", sid, rev, [PY, str(M / "m34_fix.py"), sid, KEYS[k % 2], str(8740 + (k % 10)), str(rep)],
                                 M, M / f"fix_{sid}_r{rev + 1}.out")
                    if pid:
                        k += 1; P["fix"][sid] = pid; log(f"{sid}: repair {rev + 1} started (L1 {vl[:30]})")
                continue
            if br.get(sid.split("__", 1)[1], {}).get("kind") == "band" and good:
                tj = TWINS / f"{sid}__claude" / "task.json"
                has_enc = tj.exists() and '"encircles"' in tj.read_text()
                if not ((M / "ENCIRCLES_READY").exists() and has_enc):
                    if S.get("final") != "awaiting encircles check":
                        S["final"] = "awaiting encircles check"; log(f"{sid}: band scene GOAL VALID; held until the encircles check is added")
                    continue
            if S["staged_rev"] != rev:
                if good:
                    try:
                        subprocess.run([PY, str(M / "stage_m34.py"), "stage", sid], check=True, capture_output=True, timeout=1800)
                        S["staged_rev"] = rev; S["final"] = "staged: GOAL VALID"; S["final_rev"] = rev
                        log(f"{sid}: staged (rev {rev}) L1 GOAL VALID; mated screen {m.get('passed')}")
                    except Exception as exc:  # noqa: BLE001
                        log(f"{sid}: stage failed: {exc}")
                else:
                    S["staged_rev"] = rev; S["final"] = f"not staged: L1 {vl[:60]} after {rev} repairs"; S["final_rev"] = rev
                    review(st, sid, "fails Level 1 after 2 repairs",
                           f"Rebuild passes Isaac but Level 1 is still '{vl[:60]}' after {rev} repairs. Mated self-check: "
                           f"{m.get('why')}. Level 1 report: {l1_text(sid)[:500]}",
                           "manual fix of scene.py per the Level 1 report / accept with the defect noted / exclude scene",
                           "manual fix per the Level 1 report (the report names the colliding bodies or the wrong check)")
                    log(f"{sid}: NOT staged: L1 {vl[:60]} after {rev} repairs")
        # ---- feeder
        pending_fix = any(v.get("fix_wait_logged") is not None and not v.get("final") and k2 not in P["fix"] and k2 in order
                          and status(k2) and v.get("fix_wait_logged") == len(status(k2).get("m34_repairs") or [])
                          for k2, v in st["s"].items())
        free = MAX_SESS - len(building) - len(P["fix"])
        if free > 0 and not pending_fix and not stop:
            for sid in order:
                h = R / "sources" / sid / "job.json.hold"
                if free <= 0:
                    break
                if h.exists() and not (R / "results" / f"{sid}__claude").exists():
                    h.rename(h.with_name("job.json")); free -= 1; log(f"{sid}: released to the runner")
        # ---- (d) heartbeat, (b) run watchdog
        hb = heartbeat(st, P, order, b, l1c, stop)
        st["k"] = k
        ST.write_text(json.dumps(st, indent=1))
        if stop:
            log(f"STOP/budget: {b}+{l1c}; no new sessions")
        if run_watchdog(st, P, order, hb):
            ST.write_text(json.dumps(st, indent=1))
            if not os.environ.get("M34_TEST"):
                log("STALL: re-exec with state reloaded from disk")
                os.execv(sys.executable, [sys.executable, str(Path(__file__).resolve())])
        if once:
            return st
        time.sleep(LOOP_S)


if __name__ == "__main__":
    main()
