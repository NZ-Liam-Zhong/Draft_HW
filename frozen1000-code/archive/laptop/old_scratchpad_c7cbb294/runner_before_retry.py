"""Scene host side: build one RoboSimStudio twin per queued clip, several at once, each agent capped at an hour.

For each job (a clip and an agent), in its slot (a GPU and a page port):

1. ``./ctl new <name> --ref clip.mp4 [--ref camera.json]`` in examples/live: the twin folder, ``job.json`` beside it.
2. ``CUDA_VISIBLE_DEVICES=<gpu> ./ctl up --port <port>``: the live page on that GPU, started by the runner,
   outside any agent sandbox.
3. The agent in the twin folder with prompt.md, sandboxed, killed at the deadline; it may finish early.
   - Codex: ``codex exec -s workspace-write`` with sockets allowed (./ctl needs the page's socket); writes only
     inside the twin folder.
   - Gemini (gemini-4-argon): file tools plus a shell allowlist (./ctl, date, read-only commands); anything else is
     refused, since headless mode has nobody to approve it.
4. ``./ctl check``, ``./ctl quit``; then the Isaac export and its three gates into ``~/rss/results/<name>/isaac``.
5. ``~/rss/results/<name>/status.json``: timings, exits, check, gates, deliverables -- written last (done marker).

Jobs come from ``~/rss/sources/<scene_id>/job.json`` (put there by push_sources.py) in queue order. A job whose
status.json exists is skipped; one that was cut short is started again from a clean twin.

    python runner.py --gpus 0,1 --per-gpu 3 --agents codex,gemini [--both] [--limit N]
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

HOME = Path.home()
ROOT = HOME / "rss"
REPO = ROOT / "robosimstudio"
LIVE = REPO / "examples" / "live"
PIPE = ROOT / "rss_real2sim_pipeline"
SOURCES = ROOT / "sources"
RESULTS = ROOT / "results"
LOGS = ROOT / "runner" / "logs"
PY = REPO / ".venv" / "bin" / "python"
ISAAC_PY = ROOT / "isaac" / "bin" / "python"
NODE_BIN = sorted((HOME / ".nvm" / "versions" / "node").glob("v22*/bin"))
CODEX_KEYS = sorted((HOME / ".codex-rss").glob("k*"))
AGENT_SECONDS = 3600
SETTLE_STEPS = 100
MAX_RESTARTS = 2
RESUME_NOTE = """CONTINUING: an earlier session on this twin stopped early with an error (an API or network failure), \
not by your choice. The folder holds its work. Before anything else read REPORT.md, scene.py and task.json if \
present, run `./ctl log` and open the last look sheet it names; then carry on from there, don't start over. \
About {minutes} minutes remain.

"""
# Gemini's shell allowlist: the page's command line and read-only inspection. Prefix match, per Gemini CLI.
GEMINI_SHELL = ["./ctl", "date", "ls", "cat", "head", "tail", "wc", "grep", "find", "pwd", "file"]

_lock = threading.Lock()
_stop = threading.Event()


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def log(msg: str) -> None:
    line = f"{now()} {msg}"
    print(line, flush=True)
    with _lock, open(LOGS / "runner.log", "a") as f:
        f.write(line + "\n")


def base_env(gpu: int) -> dict:
    env = dict(os.environ)
    env["CUDA_VISIBLE_DEVICES"] = str(gpu)
    env["OMNI_KIT_ACCEPT_EULA"] = "YES"
    env["PATH"] = ":".join([str(p) for p in NODE_BIN] + [str(HOME / ".local" / "bin"), env.get("PATH", "")])
    env.pop("ROBOSIMSTUDIO_DEVICE", None)
    return env


def gemini_env(env: dict) -> dict:
    # Gemini CLI 0.66 headless ignores ~/.gemini/.env; the key goes in the environment, and the folder is trusted.
    for line in (HOME / ".gemini" / ".env").read_text().splitlines():
        if line.startswith("GEMINI_API_KEY="):
            env["GEMINI_API_KEY"] = line.split("=", 1)[1].strip()
    env["GEMINI_CLI_TRUST_WORKSPACE"] = "true"
    return env


def run(cmd, *, cwd, env, log_path: Path, timeout: float, stdin_text: str | None = None) -> dict:
    """Run in its own process group; kill the whole group at the timeout. Returns exit code and seconds."""
    t0 = time.time()
    with open(log_path, "ab") as out:
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=out, stderr=subprocess.STDOUT,
                             stdin=subprocess.PIPE if stdin_text is not None else subprocess.DEVNULL,
                             start_new_session=True)
        try:
            if stdin_text is not None:
                p.stdin.write(stdin_text.encode())
                p.stdin.close()
            code = p.wait(timeout=timeout)
            timed_out = False
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGTERM)
            try:
                p.wait(timeout=30)
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                p.wait()
            code, timed_out = p.returncode, True
    return {"exit": code, "timed_out": timed_out, "seconds": round(time.time() - t0, 1)}


def ctl_json(twin: Path, args: list[str], env: dict, timeout: float = 600) -> dict:
    try:
        p = subprocess.run([str(twin / "ctl"), *args, "--json"], cwd=twin, env=env, capture_output=True,
                           text=True, timeout=timeout)
        try:
            return json.loads(p.stdout)
        except ValueError:
            return {"ok": False, "error": (p.stderr or p.stdout)[-2000:], "exit": p.returncode}
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"timed out after {timeout} s"}


def agent_command(agent: str, key_home: Path | None, twin: Path, env: dict, logs: Path):
    if agent == "codex":
        env["CODEX_HOME"] = str(key_home)
        # workspace-write blocks every socket, AF_UNIX included, and ./ctl reaches the page over run/ctl.sock:
        # sockets on, writes still confined to the twin folder (tested: a write outside is "Read-only file system").
        cmd = ["codex", "exec", "--skip-git-repo-check", "-s", "workspace-write",
               "-c", "sandbox_workspace_write.network_access=true", "--json", "-C", str(twin),
               "--output-last-message", str(logs / "agent_last_message.txt"), "-"]
        return cmd, env
    if agent == "gemini":
        env = gemini_env(env)
        allowed = ["read_file", "read_many_files", "write_file", "replace", "list_directory", "glob",
                   "search_file_content", *[f"run_shell_command({c})" for c in GEMINI_SHELL]]
        # one --allowed-tools per tool: given as a list, yargs takes the rest of the line for a positional prompt
        cmd = ["gemini", "-m", "gemini-4-argon", "--approval-mode", "auto_edit", "-o", "stream-json",
               "-p", "Follow the batch instructions given on standard input.",
               *[x for t in allowed for x in ("--allowed-tools", t)]]
        return cmd, env
    raise ValueError(agent)


def prepare_prompt(job: dict, twin: Path, deadline: float) -> str:
    camera_note = ""
    if (twin / "ref" / "camera.json").exists():
        camera_note = ("   This clip is a phone capture with its true camera: ref/camera.json has the intrinsics "
                       "(K_rgb, rgb_size) and per-frame camera poses. Use them for the scene camera's field of view "
                       "and for sizes.\n")
    return (PIPE / "runner" / "prompt.md").read_text().format(
        twin=twin, clip_rel="ref/clip.mp4", clip_name="clip.mp4", duration_s=job["duration_s"],
        dataset=job["dataset"], family=job["family"], material=job.get("material", ""),
        work_description=job.get("work_description", "") or "(none)",
        deadline=time.strftime("%H:%M:%S %Z", time.localtime(deadline)),
        minutes=int((deadline - time.time()) / 60), camera_note=camera_note,
        scene_id=job["scene_id"], clip_id=job["clip_id"])


def deliverables(twin: Path) -> dict:
    out = {"scene_py": (twin / "scene.py").exists()}
    report = (twin / "REPORT.md").read_text(errors="replace") if (twin / "REPORT.md").exists() else ""
    out["report_chars"] = len(report)
    try:
        task = json.loads((twin / "task.json").read_text())
        out["task_json"] = "ok"
        out["task_instruction"] = task.get("instruction", "")
        out["task_checks"] = len((task.get("success") or {}).get("checks") or [])
    except FileNotFoundError:
        out["task_json"] = "missing"
    except ValueError as exc:
        out["task_json"] = f"invalid: {exc}"
    run_dir = twin / "run"
    out["compares"] = len(list(run_dir.glob("cmp_*_look.png"))) if run_dir.exists() else 0
    return out


def isaac_export(twin: Path, out: Path, gpu: int, logs: Path) -> dict:
    env = base_env(gpu)
    env["PYTHONPATH"] = str(PIPE)
    res = {}
    # Building a scene that loads a USD asset goes through usd-core's UsdPhysics parser, which crashes
    # intermittently in native code (segfault): retry a crash, keep a real failure (exit 1 = validator).
    for attempt in range(3):
        res["export"] = run([str(PY), "-m", "rss_isaac_export", str(twin), "--out", str(out), "--settle",
                             str(SETTLE_STEPS)], cwd=REPO, env=env, log_path=logs / "isaac_export.log", timeout=1200)
        res["export"]["attempts"] = attempt + 1
        if res["export"]["exit"] in (0, 1):
            break
        if res["export"]["timed_out"]:
            # A very large model (thousands of joint coords: many cables or bristles) cannot step the export's
            # settle in time. Export it as built instead; the Isaac check still simulates it and fails it if
            # anything was not at rest.
            res["export"] = run([str(PY), "-m", "rss_isaac_export", str(twin), "--out", str(out), "--settle", "0"],
                                cwd=REPO, env=env, log_path=logs / "isaac_export.log", timeout=2400)
            res["export"]["settle"] = 0
            break
        if res["export"]["timed_out"]:
            # a very large model (thousands of joint coords: many cables or bristles) cannot step the export's
            # settle in time; the page already settled it, so export the state the agent left
            res["export"] = run([str(PY), "-m", "rss_isaac_export", str(twin), "--out", str(out), "--settle", "0"],
                                cwd=REPO, env=env, log_path=logs / "isaac_export.log", timeout=2400)
            res["export"]["settle"] = 0
            break
    if res["export"]["exit"] not in (0, 1):  # 1 = validator failed, the bundle is still written
        return res
    # usd-core's UsdPhysics parser (which Newton's importer calls) crashes intermittently in native code
    # (segfault / double free) on stages that parse fine on the next try; retry a native crash, not a failed gate.
    for attempt in range(3):
        res["roundtrip"] = run([str(PY), "-m", "rss_isaac_export.roundtrip", str(out)], cwd=REPO, env=env,
                               log_path=logs / "isaac_roundtrip.log", timeout=900)
        res["roundtrip"]["attempts"] = attempt + 1
        if res["roundtrip"]["exit"] in (0, 1):
            break
    res["isaac_check"] = run([str(ISAAC_PY), str(PIPE / "rss_isaac_export" / "isaac_check.py"), str(out),
                              "--gpu", "0"], cwd=REPO, env=env, log_path=logs / "isaac_check.log", timeout=900)
    # grains (Newton MPM points): stepped with the Newton bundled in Isaac's env; a no-op on a scene without any
    res["grain_check"] = run([str(ISAAC_PY), str(PIPE / "rss_isaac_export" / "grain_check.py"), str(out), "--gpu", "0"],
                             cwd=REPO, env=env, log_path=logs / "grain_check.log", timeout=900)
    for name in ("validation", "roundtrip", "isaac_check", "grain_check"):
        try:
            j = json.loads((out / f"{name}.json").read_text())
            res[f"{name}_ok"] = j.get("ok")
        except (FileNotFoundError, ValueError):
            res[f"{name}_ok"] = None
    return res


def do_job(job: dict, agent: str, key_home: Path | None, gpu: int, port: int) -> None:
    name = f"{job['scene_id']}__{agent}"
    twin = LIVE / "twins" / name
    result = RESULTS / name
    if (result / "status.json").exists():
        return
    logs = LOGS / name
    shutil.rmtree(logs, ignore_errors=True)
    logs.mkdir(parents=True)
    shutil.rmtree(twin, ignore_errors=True)  # a job cut short starts clean
    shutil.rmtree(result, ignore_errors=True)
    result.mkdir(parents=True)
    env = base_env(gpu)
    status = {"name": name, "scene_id": job["scene_id"], "clip_id": job["clip_id"], "agent": agent,
              "model": "gemini-4-argon (thinking MEDIUM)" if agent == "gemini" else "codex (CODEX_HOME config)",
              "codex_key": key_home.name if key_home else None, "gpu": gpu, "port": port,
              "material": job.get("material"), "started_at": now()}
    t_start = time.time()
    src = SOURCES / job["scene_id"]
    refs = ["--ref", str(src / "clip.mp4")]
    if (src / "camera.json").exists():
        refs += ["--ref", str(src / "camera.json")]
    status["new"] = ctl_json(LIVE, ["new", name, *refs], env, timeout=120)
    if not status["new"].get("ok"):
        status["outcome"] = "new failed"
        return finish(status, result, t_start)
    (twin / "job.json").write_text(json.dumps(job, indent=2, ensure_ascii=False))
    status["up"] = ctl_json(twin, ["up", "--port", str(port), "--timeout", "600"], env, timeout=700)
    if "error" in status["up"]:
        status["outcome"] = "page did not come up"
        return finish(status, result, t_start)
    deadline = time.time() + AGENT_SECONDS
    status["deadline"] = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(deadline))
    prompt = prepare_prompt(job, twin, deadline)
    (logs / "prompt.txt").write_text(prompt)
    log(f"{name}: agent {agent} on gpu {gpu} port {port}, deadline {status['deadline']}")
    status["agent_runs"] = []
    for attempt in range(1 + MAX_RESTARTS):
        cmd, aenv = agent_command(agent, key_home, twin, dict(env), logs)
        text = prompt if attempt == 0 else RESUME_NOTE.format(minutes=int((deadline - time.time()) / 60)) + prompt
        r = run(cmd, cwd=twin, env=aenv, log_path=logs / "agent.jsonl",
                timeout=max(60.0, deadline - time.time()), stdin_text=text)
        status["agent_runs"].append(r)
        delivered = (twin / "task.json").exists() and (twin / "REPORT.md").stat().st_size > 300
        # An agent that stops with an error (an API or network failure) before delivering, with time left,
        # is started again on the same folder; a clean exit or the deadline ends the job.
        if r["timed_out"] or r["exit"] == 0 or delivered or deadline - time.time() < 300:
            break
        log(f"{name}: agent exited {r['exit']} after {r['seconds']:.0f} s without delivering; restarting")
    status["agent_run"] = {"exit": status["agent_runs"][-1]["exit"],
                           "timed_out": status["agent_runs"][-1]["timed_out"],
                           "seconds": round(sum(r["seconds"] for r in status["agent_runs"]), 1),
                           "restarts": len(status["agent_runs"]) - 1}
    status["check"] = ctl_json(twin, ["check"], env, timeout=900)
    ctl_json(twin, ["quit"], env, timeout=60)
    status["deliverables"] = deliverables(twin)
    status["isaac"] = isaac_export(twin, result / "isaac", gpu, logs)
    status["outcome"] = "finished early" if not status["agent_run"]["timed_out"] else "hit the hour cap"
    finish(status, result, t_start)


def finish(status: dict, result: Path, t_start: float) -> None:
    status["finished_at"] = now()
    status["total_seconds"] = round(time.time() - t_start, 1)
    (result / "status.json").write_text(json.dumps(status, indent=2, ensure_ascii=False))
    log(f"{status['name']}: {status.get('outcome')} in {status['total_seconds']:.0f} s")


def jobs_in_order(queue: Path, agents: list[str], both: bool, limit: int, material: str, only: list[str]):
    rows = list(csv.DictReader(open(queue)))
    if material:
        rows = [r for r in rows if r.get("material") == material]
    if only:
        rows = [r for r in rows if r["scene_id"] in only]
    if limit:
        rows = rows[:limit]
    alt = itertools.cycle(agents)
    for r in rows:
        for agent in (agents if both else [next(alt)]):
            yield r["scene_id"], agent


def warm(gpus: list[int]) -> None:
    """The first path-traced picture on a GPU compiles shaders for minutes (cached on disk after); do it first."""
    code = ("import robosimstudio as rss\ns=rss.Scene(); s.add(rss.box(name='c', half=(0.03,0.03,0.03), "
            "at=(0,0,0.03)))\nsim=s.build(); sim.render()\nprint('warm')")
    ps = [subprocess.Popen([str(PY), "-c", code], env=base_env(g), cwd=REPO, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL) for g in gpus]
    for p in ps:
        p.wait()
    log(f"warmed GPUs {gpus}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", default=str(PIPE / "queue" / "queue.csv"))
    ap.add_argument("--gpus", default="0,1")
    ap.add_argument("--per-gpu", type=int, default=3)
    ap.add_argument("--agents", default="codex", help="codex (the batch default) or codex,gemini")
    ap.add_argument("--both", action="store_true", help="run every clip with every agent (for comparing them)")
    ap.add_argument("--material", default="rigid")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", default="")
    ap.add_argument("--port-base", type=int, default=8100)
    a = ap.parse_args(argv)
    LOGS.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    gpus = [int(g) for g in a.gpus.split(",")]
    agents = a.agents.split(",")
    only = [s for s in a.only.split(",") if s]
    pending = list(jobs_in_order(Path(a.queue), agents, a.both, a.limit, a.material, only))
    keys = itertools.cycle(CODEX_KEYS)
    log(f"runner: {len(pending)} jobs, gpus {gpus} x {a.per_gpu}, agents {agents}, both={a.both}")
    warm(gpus)
    slots = [(g, i) for i in range(a.per_gpu) for g in gpus]

    def worker(slot_index: int, gpu: int) -> None:
        port = a.port_base + slot_index
        while not _stop.is_set():
            with _lock:
                job = None
                for k, (sid, agent) in enumerate(pending):
                    if (RESULTS / f"{sid}__{agent}" / "status.json").exists():
                        continue
                    if (SOURCES / sid / "job.json").exists():
                        job = pending.pop(k)
                        break
                key = next(keys) if job and job[1] == "codex" else None
                left = len(pending)
            if job is None:
                if not left:
                    return
                time.sleep(30)  # the next clip is still uploading
                continue
            sid, agent = job
            data = json.loads((SOURCES / sid / "job.json").read_text())
            try:
                do_job(data, agent, key, gpu, port)
            except Exception as exc:  # noqa: BLE001 - one bad job must not stop the slot
                log(f"{sid}__{agent}: runner error {type(exc).__name__}: {exc}")

    threads = [threading.Thread(target=worker, args=(n, g), daemon=True) for n, (g, _) in enumerate(slots)]
    for t in threads:
        t.start()
        time.sleep(20)  # stagger page start-ups
    for t in threads:
        t.join()
    log("runner: queue empty")
    return 0


if __name__ == "__main__":
    sys.exit(main())
