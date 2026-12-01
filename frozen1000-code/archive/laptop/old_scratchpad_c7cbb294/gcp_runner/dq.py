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


def tree_hash(root: Path, names=("scene.py", "task.json", "assets")) -> dict:
    out = {}
    for n in names:
        p = root / n
        files = [p] if p.is_file() else sorted(q for q in p.rglob("*") if q.is_file()) if p.exists() else []
        h = hashlib.sha256()
        for f in files:
            h.update(str(f.relative_to(root)).encode()); h.update(f.read_bytes())
        out[n] = h.hexdigest()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scene"); ap.add_argument("--key", default=""); ap.add_argument("--agent", default="claude"); ap.add_argument("--port", type=int, default=8201)
    ap.add_argument("--minutes", type=int, default=180); ap.add_argument("--gpu", type=int, default=0)
    ap.add_argument("--level", default="rss", help="rss (old live-page brief) or level1 (Isaac goal state)")
    a = ap.parse_args()
    sid = a.scene; name = f"{sid}__doab" if a.level == "rss" else f"{sid}__{a.level}"
    if a.agent == "claude" and not a.key:
        sys.exit("--key is needed for claude")
    work = Path.home() / "rss" / ("doability" if a.level == "rss" else "doab_" + a.level) / sid; logs = work / "logs"; logs.mkdir(parents=True, exist_ok=True)
    src = work / "src"
    subprocess.run(["gcloud", "storage", "rsync", "-r", f"{BUCKET}/to_gcp/doability/{sid}", str(src)], check=True,
                   capture_output=True)
    twin = runner.LIVE / "twins" / name
    if not twin.exists():
        shutil.copytree(src / "twin", twin, symlinks=True)
    (twin / "ctl").chmod(0o755)  # the bucket copy drops the execute bit
    (twin / "doability").mkdir(exist_ok=True)
    res = {"scene": sid, "started": runner.now(), "agent": a.agent, "key": Path(a.key).name if a.key else "gemini"}
    before = tree_hash(twin)
    env = runner.base_env(a.gpu)
    env["PYTHON"] = str(runner.REPO / ".venv" / "bin" / "python")  # the twin's ctl falls back to $PYTHON (no checkout ctl here)
    if a.level in ("level1", "level2", "level2a"):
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
        brief = {"level1": "prompt_level1.md", "level2": "prompt_level2.md", "level2a": "prompt_level2a.md"}.get(a.level, "prompt_doability.md")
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
    d = next((p for p in (twin / "doability" / "DOABILITY_L2A.md", twin / "doability" / "DOABILITY_L2.md", twin / "doability" / "DOABILITY_L1.md", twin / "DOABILITY.md", twin / "doability" / "DOABILITY.md")
              if p.exists()), twin / "doability" / "DOABILITY.md")
    res["verdict_line"] = d.read_text().splitlines()[0][:200] if d.exists() else "(no DOABILITY.md)"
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
        shutil.copy(f, out / f.name)
    shutil.copytree(logs, out / "logs", dirs_exist_ok=True); shutil.copy(work / "result.json", out / "result.json")
    subprocess.run(["gcloud", "storage", "rsync", "-r", str(out), f"{BUCKET}/from_gcp/doability_{a.level}/{sid}"],
                   capture_output=True)
    print(json.dumps({k: res[k] for k in ("scene", "verdict_line", "scene_unchanged", "held")}, default=str))


if __name__ == "__main__":
    main()
