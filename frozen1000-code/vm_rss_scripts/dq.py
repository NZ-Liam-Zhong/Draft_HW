"""Doability queue for one scene (GCP, 2026-11-12). Usage:
    python3 dq.py SCENE_ID --key ~/.claude-rss/k1.env --port 8201 [--minutes 180]
Pulls the twin from gs://rss-frozen1000-sync/to_gcp/doability/SCENE_ID, starts its live page, runs one Claude
session with prompt_doability.md, then: the blocked-call check on the agent's log, a hash check that scene.py,
task.json and assets/ are unchanged (the rules forbid editing them), and uploads doability/ + the take + logs to
gs://rss-frozen1000-sync/from_gcp/doability/SCENE_ID. Writes ~/rss/doability/SCENE_ID/result.json."""
import argparse, hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(Path.home() / "rss" / "rss_real2sim_pipeline" / "runner"))
import runner  # noqa: E402  (constants and helpers only; main() is not run)

BUCKET = "gs://rss-frozen1000-sync"


import re as _re
_STAMPED_PART = _re.compile(r"_\d{12,}$")
_TEXT_SUFFIXES = {".usda", ".json", ".py", ".txt", ".mtl", ".obj"}


def _semantic_bytes(f: Path) -> bytes:
    """A file's bytes for the change check, with machine-specific absolute paths normalised: a twin whose scene
    code regenerates its USD assets on every build (9b0e9e45: make_printer -> printer.usda) writes the same content
    with this host's twin path in its asset references, which is not a change to the scene."""
    b = f.read_bytes()
    if f.suffix.lower() not in _TEXT_SUFFIXES:
        return b
    import re

    t = b.decode("utf-8", "replace")
    t = re.sub(r"@[^@\n]*/assets/", "@ASSETS/", t)
    t = re.sub(r"/[^\s\"'@]*?/twins/[^/\s\"'@]+/", "TWIN/", t)
    # float noise (a regenerated asset re-derives the same numbers to the last bits) and formatting
    t = re.sub(r"-?\d+\.\d+(?:[eE][-+]?\d+)?", lambda m: f"{float(m.group(0)):.6g}", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\s*\n\s*", "\n", t)
    return t.encode()


def tree_hash(root: Path, names=("scene.py", "task.json", "assets")) -> dict:
    out = {}
    for n in names:
        p = root / n
        files = [p] if p.is_file() else sorted(q for q in p.rglob("*") if q.is_file()) if p.exists() else []
        # generator-owned, time-stamped output (019fe16f's props.py writes assets/render_<time_ns>/ on every build)
        files = [q for q in files if not any(_STAMPED_PART.search(part) for part in q.relative_to(root).parts)]
        h = hashlib.sha256()
        for f in files:
            h.update(str(f.relative_to(root)).encode()); h.update(_semantic_bytes(f))
        out[n] = h.hexdigest()
    return out



def _measured_level1_verdict(twin, d, line):
    """A Level 1 'GOAL VALID' line the measurement does not support: the measured verdict to use instead, else None.
    The label comes from doability/level1/level1_result.json (pass, stable, finite) so it cannot disagree with it."""
    try:
        if not str(line).startswith("GOAL VALID") or not str(d.name).startswith("DOABILITY_L1"):
            return None
        lr = twin / "doability" / "level1" / "level1_result.json"
        if not lr.exists():
            return "GOAL NOT MEASURED: no doability/level1/level1_result.json (agent wrote GOAL VALID)"
        r = json.loads(lr.read_text())
        if r.get("pass") is True and r.get("stable") is not False and r.get("finite") is not False:
            return None
        return (f"GOAL INVALID (measured: pass={r.get('pass')}, checks_pass={r.get('checks_pass')}, "
                f"stable={r.get('stable')}, finite={r.get('finite')}; agent wrote GOAL VALID)")
    except Exception as exc:  # noqa: BLE001
        return f"GOAL NOT MEASURED: level1_result unreadable ({type(exc).__name__})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene"); ap.add_argument("--key", default=""); ap.add_argument("--agent", default="claude"); ap.add_argument("--port", type=int, default=8201)
    ap.add_argument("--minutes", type=int, default=180); ap.add_argument("--gpu", type=int, default=0)
    ap.add_argument("--level", default="rss", help="rss (old live-page brief), level1, level2, level2a or level2op")
    ap.add_argument("--group", type=int, default=None, help="level2op: the operation group index (group_ops autoscore order)")
    a = ap.parse_args()
    if a.level == "level2op" and a.group is None:
        sys.exit("--level level2op needs --group K")
    sid = a.scene; name = f"{sid}__doab" if a.level == "rss" else f"{sid}__{a.level}"
    if a.level == "level2op":
        name = f"{sid}__level2op_g{a.group}"
    if a.agent == "claude" and not a.key:
        sys.exit("--key is needed for claude")
    work = Path.home() / "rss" / ("doability" if a.level == "rss" else "doab_" + a.level) / (sid if a.level != "level2op" else f"{sid}__g{a.group}")
    logs = work / "logs"; logs.mkdir(parents=True, exist_ok=True)
    src = work / "src"
    for attempt in range(4):  # the bucket pull can fail transiently (many sessions starting at once): retry
        r = subprocess.run(["gcloud", "storage", "rsync", "-r", f"{BUCKET}/to_gcp/doability/{sid}", str(src)],
                           capture_output=True, text=True)
        if r.returncode == 0 and (src / "twin" / "task.json").exists() and (src / "isaac").exists():
            break
        time.sleep(20 * (attempt + 1))
    else:
        sys.exit(f"pull of {BUCKET}/to_gcp/doability/{sid} failed 4 times: {r.stderr[-400:]}")
    twin = runner.LIVE / "twins" / name
    if not twin.exists():
        shutil.copytree(src / "twin", twin, symlinks=True)
    (twin / "ctl").chmod(0o755)  # the bucket copy drops the execute bit
    (twin / "doability").mkdir(exist_ok=True)
    res = {"scene": sid, "started": runner.now(), "agent": a.agent, "key": Path(a.key).name if a.key else "gemini"}
    before = tree_hash(twin)
    env = runner.base_env(a.gpu)
    env["PYTHON"] = str(runner.REPO / ".venv" / "bin" / "python")  # the twin's ctl falls back to $PYTHON (no checkout ctl here)
    if a.level in ("level1", "level2", "level2a", "level2op"):
        if not (twin.parent / "isaac").exists():
            pass
        isaac_dir = twin.parent / f"{sid}__isaac"
        if not isaac_dir.exists():
            shutil.copytree(src / "isaac", isaac_dir)
        link = twin / ".." / "isaac"
        # the brief says ../isaac: give the twin its own sibling folder name through a symlink inside doability/
        (twin / "doability").mkdir(exist_ok=True)
        up = {"ok": True, "note": "level1: no page"}
    else:
        up = runner.ctl_json(twin, ["up", "--port", str(a.port), "--timeout", "900"], env, timeout=1000)
    res["up"] = {k: up.get(k) for k in ("ok", "error", "url")}
    if "error" in up and "already" not in str(up.get("error")):
        res["outcome"] = "page did not come up"
    else:
        (twin / ".page_port").write_text(str(a.port))
        deadline = time.time() + a.minutes * 60
        brief = {"level1": "prompt_level1.md", "level2": "prompt_level2.md", "level2a": "prompt_level2a.md",
                 "level2op": "prompt_level2op.md"}.get(a.level, "prompt_doability.md")
        prior = ""
        # goal hints: a goal.json from an earlier Level 1 attempt of this scene (archived on this VM or in the bucket)
        if a.level == "level1":
            import glob as _g
            cands = sorted(_g.glob(str(Path.home() / "rss" / "doab_level1_old" / f"{sid}.*" / "out" / "doability" / "goal.json")))
            if not cands:
                gb = work / "prior_goal"
                subprocess.run(["gcloud", "storage", "cp", f"{BUCKET}/from_gcp/doability_level1/{sid}/doability/goal.json",
                                str(gb / "goal.json")], capture_output=True)
                cands = [str(gb / "goal.json")] if (gb / "goal.json").exists() else []
            if cands:
                (twin / "doability").mkdir(exist_ok=True)
                shutil.copy(cands[-1], twin / "doability" / "prior_goal.json")
                prior += ("\nGOAL HINT: an earlier Level 1 attempt of this scene (run with an older, buggier evaluator) wrote "
                          "`doability/prior_goal.json`. Start from it: copy it to `doability/goal.json`, run, and only change "
                          "what the results show is wrong. This should take one or two runs.\n")
        pf = src / "prior_level1.py"
        if a.level == "level1" and pf.exists():
            prior += ("\nAn earlier run in the RoboSimStudio simulator already worked out goal poses for this scene, in the same "
                     "world frame: `doability/prior_level1.py` (its numbers are a starting point; re-check them).\n")
            shutil.copy(pf, twin / "doability" / "prior_level1.py")
        prompt = (HERE / brief).read_text().replace("{prior}", prior).replace("{deadline}", time.strftime(
            "%H:%M:%S %Z", time.localtime(deadline))).replace("{minutes}", str(a.minutes))
        if a.level == "level1":
            prompt = prompt.replace("../isaac", str(twin.parent / f"{sid}__isaac"))
        if a.level in ("level2", "level2a"):
            l1 = runner.LIVE / "twins" / f"{sid}__level1" / "doability"
            if not (l1 / "DOABILITY_L1.md").exists():  # Level 1 ran on the other VM: take its uploaded outputs
                l1 = work / "level1_from_bucket"
                subprocess.run(["gcloud", "storage", "rsync", "-r", f"{BUCKET}/from_gcp/doability_level1/{sid}/doability",
                                str(l1)], capture_output=True)
            v1 = (l1 / "DOABILITY_L1.md").read_text().splitlines()[0] if (l1 / "DOABILITY_L1.md").exists() else "(no Level 1 verdict)"
            if (l1 / "goal.json").exists():
                shutil.copy(l1 / "goal.json", twin / "doability" / "goal.json")
            prompt = prompt.replace("{bundle}", str(twin.parent / f"{sid}__isaac")).replace("{level1}", v1)
            if a.level == "level2a":
                l2 = runner.LIVE / "twins" / f"{sid}__level2" / "doability"
                if not (l2 / "DOABILITY_L2.md").exists():
                    l2 = work / "level2_from_bucket"
                    subprocess.run(["gcloud", "storage", "rsync", "-r", f"{BUCKET}/from_gcp/doability_level2/{sid}/doability",
                                    str(l2)], capture_output=True)
                v2 = (l2 / "DOABILITY_L2.md").read_text().splitlines()[0] if (l2 / "DOABILITY_L2.md").exists() else "(no Level 2 verdict)"
                if l2.exists():
                    shutil.copytree(l2, twin / "doability" / "prev_level2", dirs_exist_ok=True,
                                    ignore=shutil.ignore_patterns("*.mp4"))
                prompt = prompt.replace("{level2}", v2)
        if a.level == "level2op":
            prompt = level2op_prepare(a, sid, twin, work, prompt)
        if prompt is None:  # level2op: op_start refused the start state (settle probe) -> no agent session
            res["outcome"] = "start state refused"
            res["start_refused"] = (work / "start_refused.txt").read_text()[-1500:]
        else:
            (logs / "prompt_doability.txt").write_text(prompt)
            runs = runner.run_agent(name, a.agent, Path(a.key) if a.key else None, twin, env, logs, prompt, deadline,
                                    mode="doability")
            res["agent_runs"] = runs
        if a.level != "level1":
            runner.ctl_json(twin, ["quit"], env, timeout=400)
    after = tree_hash(twin)
    res["scene_unchanged"] = before == after
    res["changed"] = [k for k in before if before[k] != after.get(k)]
    b = subprocess.run([sys.executable, str(HERE / "blocked_calls.py"), str(logs / "agent.jsonl")],
                       capture_output=True, text=True)
    try:
        res["tool_calls"] = json.loads(b.stdout)
    except Exception:
        res["tool_calls"] = {"error": b.stdout[-300:] + b.stderr[-300:]}
    if a.level == "level2a" and (twin / "doability" / "operations.json").exists():
        runs = sorted(str(p) for p in (twin / "doability").glob("level2a*/level2_result.json"))
        sc = subprocess.run([str(runner.REPO / ".venv" / "bin" / "python"), str(HERE / "group_ops.py"), "score", str(twin),
                             str(twin.parent / f"{sid}__isaac"), str(twin / "doability" / "operations.json"), *runs],
                            capture_output=True, text=True)
        try:
            res["l2a_score"] = json.loads(sc.stdout)
        except Exception:
            res["l2a_score"] = {"error": (sc.stdout + sc.stderr)[-400:]}
    if a.level == "level2op":
        res["level2op"] = level2op_score(twin, twin.parent / f"{sid}__isaac", a.group)
        try:
            sc = (json.loads((twin / "doability" / "start_goal.json").read_text()).get("_meta") or {}).get("settle_check") or {}
            res["start_drift_mm"] = sc.get("start_drift_mm")
            res["level2op"]["start_drift_mm"] = sc.get("start_drift_mm")
        except Exception:  # noqa: BLE001
            pass
    d = next((p for p in (twin / "doability" / "DOABILITY_L2OP.md", twin / "doability" / "DOABILITY_L2A.md", twin / "doability" / "DOABILITY_L2.md", twin / "doability" / "DOABILITY_L1.md", twin / "DOABILITY.md", twin / "doability" / "DOABILITY.md")
              if p.exists()), twin / "doability" / "DOABILITY.md")
    res["verdict_line"] = d.read_text().splitlines()[0][:200] if d.exists() else "(no DOABILITY.md)"
    _mv = _measured_level1_verdict(twin, d, res["verdict_line"])
    if _mv:
        res["agent_verdict_line"] = res["verdict_line"]
        res["verdict_line"] = _mv
    if res.get("outcome") == "start state refused":
        res["verdict_line"] = "START STATE REFUSED: " + res.get("start_refused", "").strip().splitlines()[-1][:180]
    res["held"] = (not res["scene_unchanged"]) or res["tool_calls"].get("blocked", 0) > 0
    res["finished"] = runner.now()
    (work / "result.json").write_text(json.dumps(res, indent=1, default=str))
    out = work / "out"; out.mkdir(exist_ok=True)
    for p in ("doability", "DOABILITY.md"):
        q = twin / p
        if q.is_dir():
            shutil.copytree(q, out / p, dirs_exist_ok=True)
        elif q.exists():
            shutil.copy(q, out / p)
    for f in list((twin / "run").glob("doability_take*")) + list((twin / "doability").glob("level2*/take*.mp4")):
        if a.level == "level2op":
            (out / f.parent.name).mkdir(exist_ok=True); shutil.copy(f, out / f.parent.name / f.name); continue
        shutil.copy(f, out / f.name)
    shutil.copytree(logs, out / "logs", dirs_exist_ok=True); shutil.copy(work / "result.json", out / "result.json")
    dest = f"{BUCKET}/from_gcp/doability_{a.level}/{sid}" if a.level != "level2op" else \
        f"{BUCKET}/from_gcp/doability_level2op/{sid}__g{a.group}"
    subprocess.run(["gcloud", "storage", "rsync", "-r", str(out), dest], capture_output=True)
    print(json.dumps({k: res[k] for k in ("scene", "verdict_line", "scene_unchanged", "held")}, default=str))


RSS_PY = str(runner.REPO / ".venv" / "bin" / "python")


def level2op_prepare(a, sid, twin, work, prompt):
    """Start state for operation a.group from the scene's Level 1 goal (op_start.py) and the prompt's blanks."""
    bundle = twin.parent / f"{sid}__isaac"
    d = twin / "doability"; d.mkdir(exist_ok=True)
    goal = runner.LIVE / "twins" / f"{sid}__level1" / "doability" / "goal.json"
    if not goal.exists():
        goal = work / "level1_from_bucket" / "goal.json"
        goal.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["gcloud", "storage", "cp", f"{BUCKET}/from_gcp/doability_level1/{sid}/doability/goal.json",
                        str(goal)], capture_output=True)
    sys.path.insert(0, str(HERE))
    import l2op_common as _C
    l2a = _C.local_runs_dir(sid)  # L2a runs on this VM, else Level 2 runs
    if l2a is None:
        for lvl in ("level2a", "level2"):
            l2a = work / f"{lvl}_from_bucket"
            subprocess.run(["gcloud", "storage", "rsync", "-r", "-x", r".*\.mp4$",
                            f"{BUCKET}/from_gcp/doability_{lvl}/{sid}/doability", str(l2a)], capture_output=True)
            if _C.l2a_runs(l2a):
                break
    if goal.exists():
        shutil.copy(goal, d / "level1_goal.json")
        r = subprocess.run([RSS_PY, str(HERE / "op_start.py"), str(twin), str(bundle), str(a.group), str(goal),
                            "--out", str(d / "start_goal.json"), "--l2a", str(l2a), "--settle-check"],
                           capture_output=True, text=True)
        meta = r.stdout.strip() or r.stderr[-800:]
        if r.returncode != 0:
            (work / "start_refused.txt").write_text((r.stdout + "\n" + r.stderr)[-4000:])
            return None
    else:
        (d / "start_goal.json").write_text(json.dumps({"poses": {}, "joints": {}, "mechanisms": {},
                                                       "_meta": {"note": "no Level 1 goal.json: scene start state"}}))
        meta = "no Level 1 goal.json found: the start state is the scene's own start"
    if l2a.exists():
        shutil.copytree(l2a, d / "prev_level2a", dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.mp4"))
    try:
        sg = json.loads((d / "start_goal.json").read_text())
        m = sg.get("_meta") or {}
        op, checks = m.get("operation", "?"), m.get("checks", [])
    except Exception:  # noqa: BLE001
        op, checks = "?", []
    task = json.loads((twin / "task.json").read_text())["success"]["checks"]
    cj = json.dumps({i: task[i] for i in checks if 0 <= i < len(task)}, indent=1)
    return (prompt.replace("{bundle}", str(bundle)).replace("{group}", str(a.group)).replace("{operation}", op)
            .replace("{checks_json}", cj).replace("{start_meta}", meta[:3000]).replace("{sid}", sid))


def level2op_score(twin, bundle, k):
    """Pass = in at least one VALID run (valid_strict / valid_relaxed), a check of group k passes."""
    sys.path.insert(0, str(HERE))
    r = subprocess.run([RSS_PY, "-c", (
        "import sys,json;sys.path.insert(0,%r);import l2op_common as C;g,t=C.groups(%r,%r);print(json.dumps(g[%d]))"
        % (str(HERE), str(twin), str(bundle), k))], capture_output=True, text=True)
    try:
        g = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        return {"error": (r.stdout + r.stderr)[-500:]}
    out = {"group": k, "checks": g, "runs": [], "pass_strict": False, "pass_relaxed": False}
    for rp in sorted((twin / "doability").glob("level2op*/level2_result.json")):
        try:
            j = json.loads(rp.read_text())
        except Exception:  # noqa: BLE001
            continue
        ok = any((j.get("checks") or [{}] * (max(g) + 1))[i].get("pass") for i in g if i < len(j.get("checks", [])))
        fin = j.get("finite") is not False
        vs = j.get("valid_strict", j.get("valid")) is True
        vr = j.get("valid_relaxed") is True
        out["runs"].append({"run": rp.parent.name, "op_check_passes": bool(ok), "valid_strict": vs, "valid_relaxed": vr,
                            "palm_rule": j.get("palm_rule"), "invalid_reasons": (j.get("invalid_reasons") or [])[:3]})
        out["pass_strict"] |= bool(ok and fin and vs)
        out["pass_relaxed"] |= bool(ok and fin and vr)
    out["pass"] = out["pass_strict"]
    return out


if __name__ == "__main__":
    main()
