"""rss-fix-l4k orchestrator v2 for the missing-34 rebuilds (2026-11-12, after 0e4b68eb's Level 1 SCENE DEFECT).
Every 2 min:
  feeder   release held jobs (sources/<sid>/job.json.hold -> job.json, queue order) while builds + repairs < 4
  mated    after every build / repair that passed Isaac: mated_check.py (joined state 1.5 s; welds must hold)
  repair   mated fail, or Level 1 SCENE/CHECK DEFECT -> m34_fix.py (30 min Claude, same twin), max 2 per scene;
           a repair that breaks the Isaac gates is rolled back from its backup
  level1   mated pass -> push to to_gcp/doability/<sid>, dq.py level1 (<= 2 at once)
  stage    Level 1 done and not a defect (or repairs used up) -> rebuilt_missing/<frozen_id>/ + VERIFY.json
Budget: no new sessions when ~/rss/m34/STOP exists or total Claude cost > BUDGET. Log ~/rss/m34/orch.log.
"""
import csv, json, shutil, subprocess, time
from pathlib import Path

H = Path.home(); M = H / "rss/m34"; R = H / "rss"
PY = str(R / "robosimstudio/.venv/bin/python")
KEYS = [str(H / ".claude-rss/k1.env"), str(H / ".claude-rss/k2.env")]
BUDGET = 250.0; MAX_SESS = 2; L1_SLOTS = 2; MATED_SLOTS = 1; MAX_REPAIRS = 2  # coordinator 2026-11-12: keep l4k load <= ~40
ST = M / "orch2_state.json"
DEFECT = ("SCENE DEFECT", "CHECK DEFECT")


def log(m):
    with open(M / "orch.log", "a") as f:
        f.write(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + m + "\n")


def alive(pid):
    return subprocess.run(["kill", "-0", str(pid)], capture_output=True).returncode == 0


def status(sid):
    f = R / "results" / f"{sid}__claude" / "status.json"
    return json.loads(f.read_text()) if f.exists() else None


def l1_result(sid):
    f = R / "doab_level1" / sid / "result.json"
    return json.loads(f.read_text()) if f.exists() else None


def l1_text(sid):
    for p in ("out/doability/DOABILITY_L1.md", "out/DOABILITY.md", "out/doability/DOABILITY.md"):
        f = R / "doab_level1" / sid / p
        if f.exists():
            return f.read_text(errors="replace")[:3500]
    return ""


def cost(st):
    """Real spend: every Claude session's usage in each scene's agent.jsonl (builds, continuations, repairs, in-flight
    included) + every finished Level 1 run (current and superseded folders)."""
    import sys as _s
    _s.path.insert(0, str(R / "rss_real2sim_pipeline/runner"))
    import runner as _r
    b = 0.0
    for i in st["ids"]:
        jl = R / "runner/logs" / f"egoinfinity__{i}__claude" / "agent.jsonl"
        if jl.exists():
            try:
                b += (_r.claude_usage_total(jl) or {}).get("cost_usd") or 0
            except Exception:
                pass
    l1 = 0.0
    for d in (R / "doab_level1").glob("egoinfinity__*"):
        base = d.name.split("__", 1)[1].split(".prev")[0].split(".old")[0]
        if base in st["ids"] and (d / "result.json").exists():
            try:
                l1 += sum(r.get("cost_usd") or 0 for r in json.loads((d / "result.json").read_text()).get("agent_runs") or [])
            except Exception:
                pass
    return round(b, 2), round(l1, 2)

def review(st, sid, category, question, options, rec):
    """Queue a HUMAN_REVIEW row (user rule 2026-11-12); the laptop appends it to ~/Desktop/frozen1000_HUMAN_REVIEW.csv."""
    key = f"{sid}|{category}"
    if key in st.setdefault("reviewed", []):
        return
    st["reviewed"].append(key)
    with open(M / "human_review_pending.jsonl", "a") as f:
        f.write(json.dumps({"added_utc": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()), "scene_id": sid,
                            "category": category, "question": question, "options": options,
                            "recommendation": rec, "agent": "missing-34 rebuild agent", "status": "open"}) + "\n")
    log(f"{sid}: HUMAN REVIEW queued ({category})")


def report_excerpt(sid, key="MECHANISM NOT MODELLED"):
    f = R / "robosimstudio/examples/live/twins" / f"{sid}__claude" / "REPORT.md"
    try:
        t = f.read_text(errors="replace")
    except OSError:
        return ""
    i = t.upper().find(key)
    return t[i:i + 600].replace("\n", " ") if i >= 0 else ""


def add_encircles(sid):
    """Band scenes (coordinator 2026-11-13): add {"measure":"encircles","args":{"a":band,"b":stack,"axis":"auto"},
    "op":">=","value":0.9} for the task's band (the band in a distance check that is false at start; b = that check's
    stack object). Returns a note, or None when it cannot be derived."""
    tj = R / "robosimstudio/examples/live/twins" / f"{sid}__claude" / "task.json"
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


def main():
    br = json.loads((M / "briefs.json").read_text())
    st = json.loads(ST.read_text()) if ST.exists() else {"s": {}, "procs": {"l1": {}, "fix": {}, "mated": {}}}
    st["ids"] = [k for k in br if k != "0ebed0ea016d4819a9b14222c9d2e3db"]
    k = 0
    while True:
        for kind in st["procs"]:
            st["procs"][kind] = {s: p for s, p in st["procs"][kind].items() if alive(p)}
        P = st["procs"]
        b, l1c = cost(st)
        (M / "cost.json").write_text(json.dumps({"build_and_repair_usd": b, "level1_usd": l1c, "total_usd": round(b + l1c, 2),
                                                 "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}))
        stop = (M / "STOP").exists() or b + l1c > BUDGET
        order = [r["scene_id"] for r in csv.DictReader(open(M / "m34_queue.csv"))]
        building = [s for s in order if (R / "results" / f"{s}__claude").exists() and status(s) is None]
        # mated results arrive: record the rev they were run for
        for sid, S in st["s"].items():
            if sid not in P["mated"] and "mated_pending_rev" in S and (M / "mated" / sid / "mated_check.json").exists():
                S["mated_rev"] = S.pop("mated_pending_rev")
                log(f"{sid}: mated {json.loads((M / 'mated' / sid / 'mated_check.json').read_text()).get('passed')}")
        # ---- per finished scene
        for sid in order:
            S = st["s"].setdefault(sid, {"mated_rev": -1, "l1_rev": -1, "staged_rev": -1, "final": None})
            s = status(sid)
            if s is None or sid in P["fix"] or sid in P["mated"] or sid in P["l1"]:
                continue
            rev = len(s.get("m34_repairs") or [])
            ex = report_excerpt(sid)
            if ex:
                review(st, sid, "mechanism not modelled",
                       f"The rebuild agent reports the task's mechanism cannot be modelled with the current library: {ex[:400]}",
                       "accept with this mechanism voter-only / extend the library (new mechanism) / exclude scene",
                       "extend the library for this mechanism kind if more scenes need it; until then keep the scene flagged, not counted as doable",
                       )
            if S.get("restore_check_rev") != rev and rev and not (s.get("isaac") or {}).get("isaac_check_ok"):
                # last repair broke the gates: roll back to the backup taken before it
                bak = M / "bak" / f"{sid}__claude.r{rev}"
                twin = R / "robosimstudio/examples/live/twins" / f"{sid}__claude"; res = R / "results" / f"{sid}__claude"
                if bak.exists():
                    shutil.rmtree(twin, ignore_errors=True)
                    shutil.copytree(bak / "twin", twin, symlinks=True)
                    shutil.rmtree(res / "isaac", ignore_errors=True); shutil.copytree(bak / "isaac", res / "isaac")
                    s["isaac"] = dict(s["isaac"], isaac_check_ok=True, rolled_back_from_repair=rev)
                    (res / "status.json").write_text(json.dumps(s, indent=2, ensure_ascii=False))
                    log(f"{sid}: repair {rev} broke the Isaac gates; rolled back to before it")
                S["restore_check_rev"] = rev
                S["mated_rev"] = -1
            if br[sid.split("__", 1)[1]]["kind"] == "band" and (M / "ENCIRCLES_READY").exists() and not S.get("enc"):
                try:
                    note = add_encircles(sid)
                except Exception as exc:  # noqa: BLE001
                    note = None; log(f"{sid}: encircles add failed: {exc}")
                if note:
                    S["enc"] = note; log(f"{sid}: {note}")
                    if note != "present" and S.get("l1_rev", -1) >= 0:
                        S["l1_rev"] = -1  # Level 1 again with the new check
                else:
                    S["enc"] = "underivable"
                    review(st, sid, "encircles check not derivable",
                           "Band scene: could not find the task band / stack pair in task.json to add the encircles check.",
                           "add it by hand / exclude", "add by hand from REPORT.md's band and stack names")
            if not (s.get("isaac") or {}).get("isaac_check_ok"):
                S["final"] = "isaac_fail"
                atts = [(a.get("mode"), (a.get("verdict") or {}).get("class"), (a.get("verdict") or {}).get("why")) for a in s.get("attempts") or []]
                review(st, sid, "rebuild fails Isaac after retries",
                       f"RSS rebuild still fails the Isaac rest check after the runner's repair/fresh retries: {json.dumps(atts)[:500]}",
                       "one more targeted fix by an agent / rebuild with a different agent / exclude scene",
                       "one more targeted fix: the attempts' failure reports name the bodies that move")
                continue
            if S["mated_rev"] != rev:
                if len(P["mated"]) < MATED_SLOTS:
                    p = subprocess.Popen(["python3", str(M / "mated_check.py"), sid], cwd=str(M), start_new_session=True,
                                         stdout=open(M / f"mated_{sid}.out", "w"), stderr=subprocess.STDOUT)
                    P["mated"][sid] = p.pid; S["mated_pending_rev"] = rev; log(f"{sid}: mated check (rev {rev})")
                continue
            m = json.loads((M / "mated" / sid / "mated_check.json").read_text())
            l1 = l1_result(sid)
            # Level 1 always runs after the mated screen (its goal places every part, cables too, consistently;
            # the mated screen leaves attached cables where they were built, which can yank a good weld).
            if S["l1_rev"] != rev:
                if len(P["l1"]) < L1_SLOTS and not stop:
                    old = R / "doab_level1" / sid
                    if old.exists():
                        old.rename(old.with_name(f"{sid}.prev{int(time.time())}"))
                    try:
                        subprocess.run([PY, str(M / "stage_m34.py"), "push_l1", sid], check=True, capture_output=True, timeout=1800)
                        p = subprocess.Popen([PY, str(R / "dq.py"), sid, "--key", KEYS[k % 2], "--port", str(8800 + (k % 20)),
                                              "--minutes", "30", "--level", "level1", "--agent", "claude"], cwd=str(R),
                                             stdout=open(M / f"l1_{sid}_r{rev}.out", "w"), stderr=subprocess.STDOUT,
                                             start_new_session=True)
                        k += 1; P["l1"][sid] = p.pid; S["l1_rev"] = rev; log(f"{sid}: level1 start (rev {rev}; mated {m.get('passed')})")
                    except Exception as exc:  # noqa: BLE001
                        log(f"{sid}: push/level1 failed: {exc}")
                continue
            if not l1:
                continue
            vl = str(l1.get("verdict_line", "")).upper()
            good = vl.startswith("GOAL VALID")
            if not good and rev < MAX_REPAIRS:
                if S.get("fix_wait_logged") != rev:
                    S["fix_wait_logged"] = rev; log(f"{sid}: needs repair (L1 {vl[:40]}; mated {m.get('passed')})")
                if len(building) + len(P["fix"]) < MAX_SESS and not stop:
                    rep = M / "mated" / sid / f"repair_report_r{rev + 1}.txt"
                    txt = "Level 1 (goal state in Isaac) report:\n" + l1_text(sid) + "\n\n"
                    if not m.get("passed") and not m.get("skipped"):
                        txt += ("Also: Isaac mated-state self-check: with every joined mechanism set (part at `mated`) and "
                                f"nothing holding it, after 1.5 s: {m.get('why')}\n")
                    rep.write_text(txt)
                    port = 8740 + (k % 10)
                    p = subprocess.Popen([PY, str(M / "m34_fix.py"), sid, KEYS[k % 2], str(port), str(rep)], cwd=str(M),
                                         start_new_session=True, stdout=open(M / f"fix_{sid}_r{rev + 1}.out", "w"),
                                         stderr=subprocess.STDOUT)
                    k += 1; P["fix"][sid] = p.pid; log(f"{sid}: repair {rev + 1} started (L1 {vl[:30]})")
                continue
            if br[sid.split("__", 1)[1]]["kind"] == "band" and good:
                tj = (R / "robosimstudio/examples/live/twins" / f"{sid}__claude" / "task.json")
                has_enc = tj.exists() and '"encircles"' in tj.read_text()
                if not ((M / "ENCIRCLES_READY").exists() and has_enc):
                    if S.get("final") != "awaiting encircles check":
                        S["final"] = "awaiting encircles check"; log(f"{sid}: band scene GOAL VALID; held until the encircles check is added")
                    continue
            if S["staged_rev"] != rev:
                if good:
                    try:
                        subprocess.run([PY, str(M / "stage_m34.py"), "stage", sid], check=True, capture_output=True, timeout=1800)
                        S["staged_rev"] = rev; S["final"] = "staged: GOAL VALID"
                        log(f"{sid}: staged (rev {rev}) L1 GOAL VALID; mated screen {m.get('passed')}")
                    except Exception as exc:  # noqa: BLE001
                        log(f"{sid}: stage failed: {exc}")
                else:
                    S["staged_rev"] = rev; S["final"] = f"not staged: L1 {vl[:60]} after {rev} repairs"
                    review(st, sid, "fails Level 1 after 2 repairs",
                           f"Rebuild passes Isaac but Level 1 is still '{vl[:60]}' after {rev} repairs. Mated self-check: "
                           f"{m.get('why')}. Level 1 report: {l1_text(sid)[:500]}",
                           "manual fix of scene.py per the Level 1 report / accept with the defect noted / exclude scene",
                           "manual fix per the Level 1 report (the report names the colliding bodies or the wrong check)")
                    log(f"{sid}: NOT staged: L1 {vl[:60]} after {rev} repairs")
        # ---- feeder: repairs first, then held builds
        pending_fix = any(v.get("fix_wait_logged") is not None and v.get("final") is None and k2 not in P["fix"]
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
        ST.write_text(json.dumps(st, indent=1))
        if stop:
            log(f"STOP/budget: {b}+{l1c}; no new sessions")
        time.sleep(120)


if __name__ == "__main__":
    main()
