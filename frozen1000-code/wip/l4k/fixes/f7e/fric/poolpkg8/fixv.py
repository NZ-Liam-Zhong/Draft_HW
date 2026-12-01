"""Staged-fix verification on rss-fix-l4h (2026-11-12). Layout ~/rss/fixes/<sid>/:
  shipped/{isaac,twin}   pulled from gs://rss-frozen1000-sync/to_gcp/doability/<sid> (or another source), read only
  staged/{isaac,twin}    the candidate fix (twin edited; isaac copied from shipped, or re-exported when scene.py changed)
  before/ after/         measure_start + level1 outputs

    python3 fixv.py stage SID                     # copy shipped -> staged (if staged missing)
    python3 fixv.py run SID WHICH [--goal G] [--reexport] [--check]   # WHICH = before|after
    python3 fixv.py report SID                    # DIFF.patch + VERIFY.json
"""
import json, os, shutil, subprocess, sys, hashlib
from pathlib import Path

ROOT = Path.home() / "rss"; FX = Path(os.environ.get("FIX_FX", str(ROOT / "fixes")))
ISAAC_PY = ROOT / "isaac" / "bin" / "python"; DOAB = Path(os.environ.get("FIX_DOAB", str(ROOT / "isaac_doab")))
sys.path.insert(0, str(ROOT / "rss_real2sim_pipeline" / "runner"))
ENV = dict(os.environ, OMNI_KIT_ACCEPT_EULA="YES", ACCEPT_EULA="Y")


def sh(cmd, log, timeout=2400, cwd=None, env=None):
    with open(log, "ab") as f:
        f.write(("=== " + " ".join(map(str, cmd)) + "\n").encode()); f.flush()
        try:
            return subprocess.run(list(map(str, cmd)), stdout=f, stderr=subprocess.STDOUT, timeout=timeout,
                                  cwd=cwd, env=env or ENV).returncode
        except subprocess.TimeoutExpired:
            return "timeout"


def stage(sid):
    d = FX / sid
    if not (d / "staged").exists():
        (d / "staged").mkdir()
        shutil.copytree(d / "shipped" / "twin", d / "staged" / "twin", symlinks=True)
        shutil.copytree(d / "shipped" / "isaac", d / "staged" / "isaac", symlinks=True)
    for t in ("shipped", "staged"):
        c = d / t / "twin" / "ctl"
        if c.exists(): c.chmod(0o755)


def reexport(sid):
    import runner
    pre = os.environ.get("FIX_PYPATH")  # prototype library/exporter copy first on PYTHONPATH (staged only)
    if pre:
        _run = runner.run
        def run_pre(cmd, *, env, cwd=None, **kw):
            # `python -m` puts the cwd (the repo, holding its own robosimstudio/) first on sys.path: run from the
            # prototype dir instead, and point the vendored assets back at the repo
            env = dict(env); env["PYTHONPATH"] = pre + ":" + env.get("PYTHONPATH", "")
            env.setdefault("ROBOSIMSTUDIO_ASSETS", str(ROOT / "robosimstudio" / "assets"))
            if "timeout" in kw:  # v8: slow runners exceed the exporter's own 2400 s cap
                kw["timeout"] = max(kw["timeout"], float(os.environ.get("FIXV_EXPORT_TMO", "7200")))
            return _run(cmd, env=env, cwd=pre, **kw)
        runner.run = run_pre
    d = FX / sid; out = d / "staged" / "isaac"; logs = d / "after"; logs.mkdir(exist_ok=True)
    shutil.rmtree(out, ignore_errors=True)
    res = runner.isaac_export(d / "staged" / "twin", out, 0, logs)
    (logs / "reexport.json").write_text(json.dumps(res, indent=1, default=str))
    return res


def run(sid, which, goal=None, do_reexport=False, check=False):
    d = FX / sid; src = d / ("shipped" if which == "before" else "staged"); out = d / which
    out.mkdir(exist_ok=True)
    (src / "twin" / "twin_info.json").unlink(missing_ok=True)
    if do_reexport and which == "after":
        reexport(sid)
    elif check:
        sh([ISAAC_PY, ROOT / "rss_real2sim_pipeline" / "rss_isaac_export" / "isaac_check.py", src / "isaac", "--gpu", "0"],
           out / "isaac_check.log", 900, cwd=ROOT / "robosimstudio")
        if (src / "isaac" / "isaac_check.json").exists():
            shutil.copy(src / "isaac" / "isaac_check.json", out / "isaac_check.json")
    sh([ISAAC_PY, DOAB / "measure_start.py", "--bundle", src / "isaac", "--twin", src / "twin", "--out", out / "start"],
       out / "start.log", int(os.environ.get("FIXV_STEP_TMO", "1500")))
    if goal:
        sh([ISAAC_PY, DOAB / "level1.py", "--bundle", src / "isaac", "--twin", src / "twin", "--goal", goal,
            "--out", out / "level1"], out / "l1.log", int(os.environ.get("FIXV_STEP_TMO", "1500")))
    print(json.dumps(summary(out)))


def _j(p):
    try: return json.loads(Path(p).read_text())
    except Exception: return None


def fmt(c):
    k = c["check"]; a = k.get("args", {})
    return f'{k["measure"]}({",".join(str(v) for v in a.values())}) {k["op"]} {k["value"]}'


def summary(out):
    out = Path(out); s = {}
    ms = _j(out / "start" / "measure_start.json")
    if ms:
        dis = [fmt(c) for c in ms["checks"] if c.get("agrees_with_holds_at_start") is False]
        s["measure_start"] = {"start_agreement": not dis, "disagree": dis, "stable": ms.get("stable"),
                              "unmeasurable": ms.get("unmeasurable")}
    l1 = _j(out / "level1" / "level1_result.json")
    if l1:
        s["level1"] = {"pass": l1.get("pass"), "stable": l1.get("stable"),
                       "checks": f'{sum(1 for c in l1["checks"] if c.get("pass"))}/{len(l1["checks"])}',
                       "failing": [f'{fmt(c)} -> {c.get("value")}' for c in l1["checks"] if not c.get("pass")],
                       "unmeasurable": l1.get("unmeasurable"), "moved": l1.get("bodies_moved_over_20mm_after_settle")}
    for n in ("isaac_check.json",):
        j = _j(out / n)
        if j: s["isaac_check_ok"] = j.get("ok")
    rx = _j(out / "reexport.json")
    if rx: s["reexport"] = {k: v for k, v in rx.items() if k.endswith("_ok")} | {"exit": rx.get("export", {}).get("exit")}
    return s


def report(sid):
    d = FX / sid; p = []
    for f in ("task.json", "scene.py"):
        r = subprocess.run(["diff", "-u", f"shipped/twin/{f}", f"staged/twin/{f}"], cwd=d, capture_output=True, text=True)
        p.append(r.stdout)
    (d / "DIFF.patch").write_text("".join(p))
    b, a = summary(d / "before"), summary(d / "after")
    l1 = a.get("level1") or {}; ms = a.get("measure_start") or {}
    v = {"scene": sid, "before": b, "after": a,
         "goal_valid_after": bool(l1.get("pass")), "start_agreement_after": ms.get("start_agreement"),
         "verdict": "PASS" if l1.get("pass") and ms.get("start_agreement") else "FAIL"}
    (d / "VERIFY.json").write_text(json.dumps(v, indent=1))
    print(json.dumps(v, indent=1))


if __name__ == "__main__":
    cmd, sid = sys.argv[1], sys.argv[2]
    if cmd == "stage": stage(sid)
    elif cmd == "run":
        g = sys.argv[sys.argv.index("--goal") + 1] if "--goal" in sys.argv else None
        run(sid, sys.argv[3], g, "--reexport" in sys.argv, "--check" in sys.argv)
    elif cmd == "report": report(sid)
    elif cmd == "summary": print(json.dumps(summary(sys.argv[2]), indent=1))
