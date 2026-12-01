"""Level 1 for one eval-format scene (package mode), 2026-11-12. Runs from ~/rss/l1eval on a doability VM.
    python el1job.py SID --key ~/.claude-rss/k1.env --level level1
Pulls gs://rss-frozen1000-sync/to_gcp/doability/SID (the raw eval package) to ~/rss/l1eval/work/SID/pkg, then runs the
fixing agent's unmodified e_run.one() (convert -> measure_start -> scripted goals) and, when no scripted goal is valid,
its e_agent session (Claude, 45 min). Adds: package hash check (held), blocked-call count, unmodelled mechanisms.
Writes work/SID/result.json (dq.py schema) and uploads to gs://rss-frozen1000-sync/from_gcp/doability_level1/SID/."""
import argparse, hashlib, json, subprocess, sys, time
from pathlib import Path

W = Path.home() / "rss" / "l1eval"; T = W / "tools"
sys.path.insert(0, str(T)); sys.path.insert(0, str(Path.home() / "rss" / "rss_real2sim_pipeline" / "runner"))
BUCKET = "gs://rss-frozen1000-sync"


def tree_hash(root):
    h = hashlib.sha256()
    for n in ("scene.usda", "task_definition.json", "original", "deps"):
        p = root / n
        for f in ([p] if p.is_file() else sorted(q for q in p.rglob("*") if q.is_file()) if p.exists() else []):
            h.update(str(f.relative_to(root)).encode()); h.update(f.read_bytes())
    return h.hexdigest()


def unmodelled(pkg, req):
    d = json.loads((pkg / "task_definition.json").read_text()); sc = d.get("success_conditions", {}) or {}
    voter = sorted({c.get("predicate") for c in sc.get("voter_checked_clauses", []) or [] if c.get("predicate")})
    deform = sorted({x.split("(")[0] for x in req.get("not_converted", []) if "deformable argument" in x})
    return " ".join([f"voter:{v}" for v in voter] + [f"deformable:{x}" for x in deform])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("scene"); ap.add_argument("--key", required=True)
    ap.add_argument("--level", default="level1"); ap.add_argument("--test", action="store_true", help="work in test/, no upload")
    ap.add_argument("--package-task", action="store_true", help="score with the package's own doab/task_rss.json (and doab_info.json) "
                    "when it ships them: e_run's reconversion from task_definition.json runs, then the released files are put back")
    a = ap.parse_args()
    sid = a.scene; work = W / ("test" if a.test else "work") / sid; pkg = work / "pkg"; work.mkdir(parents=True, exist_ok=True)
    if (work / "result.json").exists():
        return
    for k in range(4):
        r = subprocess.run(["gcloud", "storage", "rsync", "-r", f"{BUCKET}/to_gcp/doability/{sid}", str(pkg)], capture_output=True, text=True)
        if r.returncode == 0 and (pkg / "task_definition.json").exists() and (pkg / "scene.usda").exists():
            break
        time.sleep(20 * (k + 1))
    else:
        sys.exit("pull failed: " + r.stderr[-300:])
    res = {"scene": sid, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "agent": "claude", "key": Path(a.key).name, "mode": "eval-package"}
    before = tree_hash(pkg)
    import e_run
    e_run.CONV = str(T / "convert_eval.py")
    shipped = {n: (pkg / "doab" / n).read_bytes() for n in ("task_rss.json", "doab_info.json") if (pkg / "doab" / n).exists()}
    res["package_task_md5"] = hashlib.md5(shipped["task_rss.json"]).hexdigest() if "task_rss.json" in shipped else ""
    res["package_info_md5"] = hashlib.md5(shipped["doab_info.json"]).hexdigest() if "doab_info.json" in shipped else ""
    tk = Path.home() / "rss" / "isaac_doab"
    res["toolkit_md5"] = {n: (hashlib.md5((tk / f"{n}.py").read_bytes()).hexdigest()[:8] if (tk / f"{n}.py").exists() else "") for n in ("doab_eval", "level1")}
    if a.package_task and "task_rss.json" in shipped:
        _sh = e_run.sh

        def sh_keep(cmd, log, timeout=1800):
            rc = _sh(cmd, log, timeout)
            if len(cmd) > 1 and cmd[1] == e_run.CONV:  # after the reconversion: the package's released task/info win
                d = pkg / "doab"
                for n, k in (("task_rss.json", "reconverted_task_md5"), ("doab_info.json", "reconverted_info_md5")):
                    if (d / n).exists():
                        res[k] = hashlib.md5((d / n).read_bytes()).hexdigest()
                for n, b in shipped.items():
                    (d / n).write_bytes(b)
            return rc
        e_run.sh = sh_keep
        res["task_source"] = "package"
        res["info_source"] = "package" if "doab_info.json" in shipped else "reconverted"
    else:
        res["task_source"] = res["info_source"] = "reconverted"
    req = e_run.one(pkg)
    res["requalify"] = {k: req.get(k) for k in ("verdict", "l1", "why", "goal", "n_numeric_checks", "candidates", "isaac_rest")}
    res["n_numeric_checks"] = req.get("n_numeric_checks", "")
    res["unmodelled_mechanisms"] = unmodelled(pkg, req) if (pkg / "task_definition.json").exists() else ""
    res["tool_calls"] = {"calls": 0, "blocked": 0, "examples": []}; res["agent_runs"] = []
    l1 = req.get("l1")
    rest = "" if req.get("verdict") in ("ISAAC_OK", None) else f" [scene at rest: {req.get('verdict')}]"
    if l1 in ("NO_VALID_GOAL_FOUND", "NO_SCRIPTED_GOAL") and not a.test:
        import e_agent
        sys.argv = ["e_agent.py", str(Path(a.key).expanduser()), str(pkg)]
        e_agent.main()
        ar = pkg / "doability" / "agent_result.json"
        if ar.exists():
            j = json.loads(ar.read_text()); res["agent_runs"] = [{"cost_usd": j.get("cost_usd"), "is_error": False}]
        log = pkg / "doability" / "logs" / "agent.jsonl"
        if log.exists():
            b = subprocess.run([sys.executable, str(Path.home() / "rss" / "blocked_calls.py"), str(log)], capture_output=True, text=True)
            try:
                res["tool_calls"] = json.loads(b.stdout)
            except Exception:
                res["tool_calls"] = {"error": (b.stdout + b.stderr)[-300:]}
        d = pkg / "doability" / "DOABILITY_L1.md"
        res["verdict_line"] = (d.read_text().splitlines()[0][:200] if d.exists() else "(no DOABILITY_L1.md)") + rest
        if not d.exists():
            res["agent_runs"] = [{"is_error": True}]
    elif l1 == "GOAL_VALID":
        res["verdict_line"] = f"GOAL VALID (scripted goal {req.get('goal')}){rest}"; res["agent_runs"] = [{"scripted": True}]
    elif l1 == "NOT_APPLICABLE":
        res["verdict_line"] = f"NOT APPLICABLE: {req.get('why')}{rest}"; res["agent_runs"] = [{"scripted": True}]
    else:
        res["verdict_line"] = f"{req.get('verdict')}: {str(req.get('why'))[:150]}"; res["agent_runs"] = [{"scripted": True}]
    res["scene_unchanged"] = tree_hash(pkg) == before
    res["held"] = (not res["scene_unchanged"]) or (res["tool_calls"].get("blocked", 0) or 0) > 0
    res["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    (work / "result.json").write_text(json.dumps(res, indent=1, default=str))
    if a.test:
        print(json.dumps(res, default=str)[:2000]); return
    dest = f"{BUCKET}/from_gcp/doability_level1/{sid}"
    for sub in ("doability", "doab", "doab_out"):
        if (pkg / sub).exists():
            subprocess.run(["gcloud", "storage", "rsync", "-r", str(pkg / sub), f"{dest}/{sub}"], capture_output=True)
    for f in (pkg / "requalify.json", work / "result.json"):
        if f.exists():
            subprocess.run(["gcloud", "storage", "cp", str(f), f"{dest}/{f.name}"], capture_output=True)
    print(json.dumps({k: res[k] for k in ("scene", "verdict_line", "held")}))


if __name__ == "__main__":
    main()
