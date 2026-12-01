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
   - Claude (``--agents claude``, machine E): headless Claude Code CLI, ``claude -p --output-format stream-json
     --permission-mode bypassPermissions`` as the unprivileged batch user; model RSS_CLAUDE_MODEL (claude-opus-5-5),
     key files RSS_CLAUDE_KEYS (comma list; default ~/.claude-rss/k*.env) one per job in turn, proxy RSS_CLAUDE_PROXY.
     status.json claude_usage: tokens and cost over all its sessions.
4. ``./ctl check``, ``./ctl quit``; then the Isaac export and its three gates into ``~/rss/results/<name>/isaac``.
5. ``~/rss/results/<name>/status.json``: timings, exits, check, gates, deliverables -- written last (done marker).

Jobs come from ``~/rss/sources/<scene_id>/job.json`` (put there by push_sources.py) in queue order. A job whose
status.json exists is skipped; one that was cut short is started again from a clean twin.

    python runner.py --gpus 0,1 --per-gpu 3 --agents codex,gemini [--both] [--limit N]
"""

from __future__ import annotations

import datetime
import argparse
import importlib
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import retry  # noqa: E402
try:  # fidelity (2026-11-07): minimum-effort continuation and the eval object checklist; never fatal to the runner
    import fidelity  # noqa: E402
except Exception as _exc:  # noqa: BLE001
    fidelity = None
    print(f"fidelity module not loaded ({type(_exc).__name__}: {_exc}); continuation and object gate are off",
          flush=True)

HOME = Path.home()
# RSS_ROOT: a separate tree (the mechanisms test runs beside the batch with its own checkout and results)
ROOT = Path(os.environ.get("RSS_ROOT") or HOME / "rss")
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
# Claude agent (Claude Code CLI, headless; user approved 2026-11-06, machine E): one key file per job, in turn.
# Each file holds one line ANTHROPIC_API_KEY=...; it is parsed into the agent's environment only, never logged.
CLAUDE_KEYS = [Path(p) for p in os.environ.get("RSS_CLAUDE_KEYS", "").split(",") if p.strip()] \
    or sorted((HOME / ".claude-rss").glob("k*.env"))
CLAUDE_MODEL = os.environ.get("RSS_CLAUDE_MODEL", "claude-opus-5-5")
CLAUDE_BIN = os.environ.get("RSS_CLAUDE_BIN") or str(HOME / ".claude-cli" / "bin" / "claude")
AGENT_SECONDS = 3600
SETTLE_STEPS = 100
MAX_RESTARTS = 2
REPAIR_SECONDS = 1800  # a repair session: the layout stands, a few things move
REPAIR_SECONDS_SLOW = 3600  # ... for a scene whose page took long to come up (each rebuild costs that again)
MAX_RETRIES = 2  # after the first build: e.g. a repair, then a fresh build
JOB_BUDGET_SECONDS = int(os.environ.get("RSS_JOB_BUDGET_SECONDS", "9000"))  # whole scene, all attempts (2026-11-06)
CHECK_STEPS = 100  # ./ctl check's rest window (2 s at 50 Hz; Isaac checks 1.5 s), the agent's and the runner's
ATTEMPTS = ROOT / "attempts"
RETRIES_ON = True
RESUME_NOTE = """CONTINUING: an earlier session on this twin stopped early with an error (an API or network failure), \
not by your choice. The folder holds its work. Before anything else read REPORT.md, scene.py and task.json if \
present, run `./ctl log` and open the last look sheet it names; then carry on from there, don't start over. \
About {minutes} minutes remain.

"""
# Gemini's shell allowlist: the page's command line and read-only inspection. Prefix match, per Gemini CLI.
GEMINI_SHELL = ["./ctl", "date", "ls", "cat", "head", "tail", "wc", "grep", "find", "pwd", "file",
                # doability in Isaac (2026-11-12): run the Isaac toolkit and small python helpers
                str(Path.home() / "rss" / "isaac" / "bin" / "python"), "~/rss/isaac/bin/python", "python3", "timeout", "mkdir", "cp",
                str(Path.home() / "rss" / "robosimstudio" / ".venv" / "bin" / "python"),
                "~/rss/robosimstudio/.venv/bin/python"]

_lock = threading.RLock()  # re-entrant: refresh() logs while the job lock is held (a plain Lock deadlocked)
_stop = threading.Event()


def now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def log(msg: str) -> None:
    line = f"{now()} {msg}"
    print(line, flush=True)
    # a full disk (AutoDL's file-count limit, 2026-11-04) made this raise inside a worker's error handler, which
    # killed the slot's thread: 8 of 15 slots went silent. Logging must never take a slot down.
    try:
        with _lock, open(LOGS / "runner.log", "a") as f:
            f.write(line + "\n")
    except OSError:
        pass


def base_env(gpu: int) -> dict:
    env = dict(os.environ)
    env["CUDA_VISIBLE_DEVICES"] = str(gpu)
    env["OMNI_KIT_ACCEPT_EULA"] = "YES"
    # usd-core's UsdPhysics parser races with more than one work thread (double free, segfault): a page whose
    # scene loads a USD asset died on start up now and then, and a repair session could not start
    env["PXR_WORK_THREAD_LIMIT"] = "1"
    # SuperDex (cables, bags) starts a pool of every core per page: a cable scene stepped 28% faster capped at 4
    # with the batch running (0.84 -> 1.07 steps/s) and used half the CPU
    env["ROBOSIMSTUDIO_SUPERDEX_THREADS"] = "4"
    env["PATH"] = ":".join([str(p) for p in NODE_BIN] + [str(HOME / ".local" / "bin"), env.get("PATH", "")])
    env.pop("ROBOSIMSTUDIO_DEVICE", None)
    # this root's checkout before the venv's editable install (the same path in the batch; the test's own branch)
    env["PYTHONPATH"] = str(REPO)
    return env


def gemini_env(env: dict) -> dict:
    # Gemini CLI 0.66 headless ignores ~/.gemini/.env; the key goes in the environment, and the folder is trusted.
    for line in (HOME / ".gemini" / ".env").read_text().splitlines():
        if line.startswith("GEMINI_API_KEY="):
            env["GEMINI_API_KEY"] = line.split("=", 1)[1].strip()
    env["GEMINI_CLI_TRUST_WORKSPACE"] = "true"
    return env


def claude_env(env: dict, key_file: Path | None) -> dict:
    """The Claude agent's environment: its key file's ANTHROPIC_API_KEY (parsed here, never printed or logged),
    no telemetry or auto-update traffic, and RSS_CLAUDE_PROXY as its HTTPS proxy (AutoDL cannot reach the API)."""
    if key_file is None:
        raise RuntimeError("claude agent: no key file (RSS_CLAUDE_KEYS or ~/.claude-rss/k*.env)")
    for line in key_file.read_text().splitlines():
        k, sep, v = line.strip().partition("=")
        if sep and k.strip() in ("ANTHROPIC_API_KEY", "export ANTHROPIC_API_KEY"):
            env["ANTHROPIC_API_KEY"] = v.strip().strip('"').strip("'")
    if not env.get("ANTHROPIC_API_KEY"):
        raise RuntimeError(f"claude agent: no ANTHROPIC_API_KEY in {key_file.name}")
    env.pop("ANTHROPIC_AUTH_TOKEN", None)
    env["CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"] = "1"
    env["DISABLE_AUTOUPDATER"] = "1"
    env["PATH"] = str(Path(CLAUDE_BIN).parent) + ":" + env.get("PATH", "")
    if os.environ.get("RSS_CLAUDE_PROXY"):
        p = os.environ["RSS_CLAUDE_PROXY"]
        env.update(HTTPS_PROXY=p, HTTP_PROXY=p, https_proxy=p, http_proxy=p,
                   NO_PROXY="localhost,127.0.0.1,::1", no_proxy="localhost,127.0.0.1,::1")
    return env


CLAUDE_API_ERR = ("rate_limit", "rate limit", "overloaded", "529", "429", "quota", "authentication_error",
                  "invalid x-api-key", "credit balance")


def claude_run_summary(path: Path, offset: int) -> dict:
    """This run's events in agent.jsonl (from byte ``offset``): the result event's usage and cost, the final
    message, and any API errors (rate limit, overload, auth) Claude Code retried or stopped on."""
    out: dict = {}
    errs: list[str] = []
    try:
        with open(path, "rb") as f:
            f.seek(offset)
            lines = f.read().decode(errors="replace").splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            ev = json.loads(line)
        except ValueError:
            if any(s in line.lower() for s in CLAUDE_API_ERR):
                errs.append(line.strip()[:200])
            continue
        if not isinstance(ev, dict):
            continue
        t, sub = ev.get("type"), ev.get("subtype")
        if t == "system" and sub == "api_retry":
            errs.append(f"retry status={ev.get('error_status')} {str(ev.get('error'))[:120]}")
        elif t == "result":
            u = ev.get("usage") or {}
            out["usage"] = {k: u.get(k) for k in ("input_tokens", "output_tokens", "cache_read_input_tokens",
                                                  "cache_creation_input_tokens")}
            out["cost_usd"] = ev.get("total_cost_usd")
            out["num_turns"] = ev.get("num_turns")
            out["result_subtype"] = sub
            out["is_error"] = bool(ev.get("is_error"))
            if ev.get("modelUsage"):
                out["model_usage"] = ev["modelUsage"]
            if ev.get("is_error"):
                errs.append(f"result {sub}: {str(ev.get('result') or ev.get('errors'))[:200]}")
            if isinstance(ev.get("result"), str):
                out["last_message"] = ev["result"]
        elif t == "assistant" and ev.get("error"):  # e.g. "rate_limit", "authentication_failed"
            errs.append(f"assistant error {ev.get('error')}")
    api = [e for e in errs if any(s in e.lower() for s in CLAUDE_API_ERR)]
    if errs:
        out["errors"] = errs[-5:]
    if api:
        out["api_error"] = api[-1]
    return out


def claude_usage_total(path: Path) -> dict:
    """Usage and cost summed over every Claude session in a job's agent.jsonl (all attempts and restarts)."""
    s = claude_run_summary(path, 0) if path.exists() else {}
    keys = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
    tot = {"sessions": 0, "input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0,
           "cache_creation_input_tokens": 0, "cost_usd": 0.0, "num_turns": 0}
    # A session killed at the deadline writes no result event: its API calls are summed from the assistant
    # messages (one usage per message id), so tokens are counted for every session; cost only from results.
    per_msg: dict = {}
    try:
        for line in path.read_text(errors="replace").splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if isinstance(ev, dict) and ev.get("type") == "assistant" and isinstance(ev.get("message"), dict):
                m = ev["message"]
                if m.get("id") and isinstance(m.get("usage"), dict):
                    per_msg[m["id"]] = m["usage"]
            if isinstance(ev, dict) and ev.get("type") == "result":
                tot["sessions"] += 1
                for k in keys:
                    tot[k] += int((ev.get("usage") or {}).get(k) or 0)
                tot["cost_usd"] += float(ev.get("total_cost_usd") or 0)
                tot["num_turns"] += int(ev.get("num_turns") or 0)
    except OSError:
        pass
    tot["cost_usd"] = round(tot["cost_usd"], 4)
    tot["api_calls"] = len(per_msg)
    tot["from_messages"] = {k: sum(int(u.get(k) or 0) for u in per_msg.values()) for k in keys}
    tot["model"] = CLAUDE_MODEL
    if s.get("api_error"):
        tot["last_api_error"] = s["api_error"]
    return tot


def run(cmd, *, cwd, env, log_path: Path, timeout: float, stdin_text: str | None = None) -> dict:
    """Run in its own process group; kill the whole group at the timeout. Returns exit code and seconds."""
    t0 = time.time()
    with open(log_path, "ab") as out:
        # every run in an appended log starts with a header, so a reader can take the latest run alone
        if log_path.suffix != ".jsonl":  # not into the agent's JSON-lines log
            out.write(f"=== {now()} {' '.join(str(c) for c in cmd)[:300]}\n".encode())
            out.flush()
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
        if os.environ.get("RSS_EXTERNAL_SANDBOX") == "1":
            # AutoDL containers forbid user namespaces, so Codex's own (bubblewrap) sandbox cannot start and every
            # command failed. There the whole runner runs as an unprivileged user that can write only its own scene
            # folders (the user approved this as the sandbox, 2026-11-03); Codex's flag is meant for exactly that.
            if os.geteuid() == 0:
                raise RuntimeError("RSS_EXTERNAL_SANDBOX=1 but the runner is root: refusing to run Codex unsandboxed")
            cmd = ["codex", "exec", "--skip-git-repo-check", "--dangerously-bypass-approvals-and-sandbox",
                   "--json", "-C", str(twin), "--output-last-message", str(logs / "agent_last_message.txt"), "-"]
        return cmd, env
    if agent == "gemini":
        env = gemini_env(env)
        allowed = ["read_file", "read_many_files", "write_file", "replace", "list_directory", "glob",
                   "search_file_content", *[f"run_shell_command({c})" for c in GEMINI_SHELL]]
        # one --allowed-tools per tool: given as a list, yargs takes the rest of the line for a positional prompt
        # Read fix (2026-11-12, user-approved; measured on GCP: 3 of 6 reads "Path not in workspace" without it, 0
        # with it): the CLI confines file tools to the twin folder, so the library and docs the brief points to were
        # refused. Add them as workspace directories, and turn off .gitignore filtering inside the twin.
        (twin / ".gemini").mkdir(exist_ok=True)
        (twin / ".gemini" / "settings.json").write_text(
            '{"context":{"fileFiltering":{"respectGitIgnore":false,"respectGeminiIgnore":false}}}\n')
        cmd = ["gemini", "-m", os.environ.get("RSS_GEMINI_MODEL", "gemini-4-carbon"), "--approval-mode", "auto_edit",
               "-o", "stream-json", "--include-directories", f"{REPO},{PIPE},{ROOT / 'isaac_doab'}",
               "-p", "Follow the batch instructions given on standard input.",
               *[x for t in allowed for x in ("--allowed-tools", t)]]
        return cmd, env
    if agent == "claude":
        # Headless Claude Code in the twin folder, the prompt on stdin, every event as a JSON line in agent.jsonl.
        # Unattended, nobody approves a tool call: permissions are bypassed, as Codex's are under the external
        # sandbox (the runner runs as an unprivileged user that can write only its own scene folders).
        if os.geteuid() == 0:
            raise RuntimeError("claude agent: the runner is root; run it as the unprivileged batch user")
        env = claude_env(env, key_home)
        cmd = [CLAUDE_BIN, "-p", "--model", CLAUDE_MODEL, "--output-format", "stream-json", "--verbose",
               "--permission-mode", "bypassPermissions"]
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
    out["fidelity_md"] = (twin / "FIDELITY.md").exists()
    return out


LINT_SECONDS = 300


def page_serving(twin: Path, env: dict) -> bool:
    """The twin's live page is up and serving its scene (what lint_scene.py's page mode needs)."""
    try:
        j = ctl_json(twin, ["status"], env, timeout=30)
        return bool(j.get("ok")) and j.get("serving", "scene") != "nothing"
    except Exception:  # noqa: BLE001  (no ctl in the folder, ...)
        return False


def run_lint(twin: Path, env: dict, logs: Path, out_path: Path | None = None) -> dict:
    """lint_scene.sh on the finished twin -> twin/lint.json (copied to the NAS with the twin folder; 2026-11-06).

    ADVISORY ONLY: its findings never change a verdict or block delivery, and any error or timeout is logged and
    ignored. On the live page it takes seconds; with the page down it runs --static (no build: a build takes minutes).
    """
    out: dict = {}
    dest = out_path or twin / "lint.json"
    try:
        sh = ROOT / "runner" / "lint_scene.sh"
        if not sh.exists() or not (twin / "scene.py").exists():
            return {"skipped": "no lint_scene.sh or no scene.py"}
        mode = [] if page_serving(twin, env) else ["--static"]
        lenv = dict(env, RSS_PY=str(PY))
        out = run(["bash", str(sh), *mode, "--out", str(dest)], cwd=twin, env=lenv,
                  log_path=logs / "lint.log", timeout=LINT_SECONDS)
        out["mode"] = "static" if mode else "page"
        try:
            if dest.stat().st_mtime < time.time() - out["seconds"] - 5:  # the agent's own, not this run's
                raise ValueError("lint.json not rewritten")
            j = json.loads(dest.read_text())
            out["errors"] = sum(f.get("severity") == "error" for f in j.get("findings") or [])
            out["warnings"] = sum(f.get("severity") == "warn" for f in j.get("findings") or [])
            out["rules"] = sorted({f.get("rule") for f in j.get("findings") or []
                                   if f.get("severity") in ("error", "warn")})
        except (OSError, ValueError):
            out["no_lint_json"] = True
    except Exception as exc:  # noqa: BLE001  advisory: never let the linter touch a job
        out["error"] = f"{type(exc).__name__}: {exc}"[:300]
        log(f"{twin.name}: lint skipped ({out['error']})")
    return out


# The failure categories a non-pass verdict is filed under (status.json verdict.failure_category; 2026-11-06).
FAILURE_CATEGORIES = ("content_blocked", "page_down", "export_error", "validation", "mechanism_break",
                      "mechanism_slip", "deformable_drop", "isaac_pose", "isaac_rest_drift", "grain",
                      "roundtrip_timeout", "fidelity_objects", "budget_stopped", "other")


def failure_categories(verdict: dict | None, isaac_dir: Path | None, rec: dict | None = None) -> list[str]:
    """Every category that applies to a failed attempt, most specific first (FAILURE_CATEGORIES order); [] for a
    pass. Read from the verdict and the gate reports already written (isaac_check/grain_check/validation.json)."""
    verdict, rec = verdict or {}, rec or {}
    if verdict.get("class") == "pass":
        return []
    cats = set()
    runs = rec.get("agent_runs") or []
    if rec.get("content_blocked") or any(r.get("content_blocked") for r in runs):
        cats.add("content_blocked")
    if rec.get("outcome") in ("page did not come up", "new failed") or "could not start" in str(verdict.get("why")):
        cats.add("page_down")
    chk = grain = val = {}
    if isaac_dir is not None:
        chk, grain, val = (retry._load(isaac_dir / f) for f in ("isaac_check.json", "grain_check.json",
                                                                 "validation.json"))
    isaac = rec.get("isaac") or {}
    exp = isaac.get("export") or {}
    if verdict.get("export_error") or verdict.get("class") == "no_export" or chk.get("error") \
            or (exp and exp.get("exit") not in (0, 1)):
        cats.add("export_error")
    if val.get("ok") is False or isaac.get("validation_ok") is False:
        cats.add("validation")
    if chk.get("joint_break_events"):  # a joint broke at rest
        cats.add("mechanism_break")
    elif chk.get("mechanisms_ok") is False:  # parts moved apart at rest, or a static check (break force) failed
        cats.add("mechanism_slip")
    if chk.get("deformables_ok") is False or any(
            not d.get("finite", True) or (d.get("lowest_point_drop_m") or 0) >= 0.075
            or not (d.get("simulated", True) or d.get("fully_pinned")) for d in chk.get("deformables") or []):
        cats.add("deformable_drop")
    if chk.get("pose_failures"):
        cats.add("isaac_pose")
    if chk.get("rest_failures") or (chk.get("n_bodies_over_rest_tol") or 0) > 0 or not chk.get("finite", True) \
            or verdict.get("n_escaped_in_settle"):
        cats.add("isaac_rest_drift")
    if grain.get("ok") is False or verdict.get("grain_check_ok") is False:
        cats.add("grain")
    rt = isaac.get("roundtrip") or {}
    if rt.get("timed_out"):
        cats.add("roundtrip_timeout")
    if verdict.get("fidelity_objects"):  # Isaac passed; the eval object checklist failed (2026-11-07)
        cats.add("fidelity_objects")
    if rec.get("budget_stopped"):
        cats.add("budget_stopped")
    if not cats - {"budget_stopped"}:  # nothing above names the failure
        cats.add("other")
    return [c for c in FAILURE_CATEGORIES if c in cats]


def tag_failure(verdict: dict | None, isaac_dir: Path | None, rec: dict | None = None) -> None:
    """Add failure_category (the first, most specific) and failure_categories to a non-pass verdict, in place.
    Never raises: a category is a label for the digest, not a gate."""
    try:
        if verdict is None or verdict.get("class") == "pass":
            return
        cats = failure_categories(verdict, isaac_dir, rec)
        verdict["failure_category"] = cats[0] if cats else "other"
        verdict["failure_categories"] = cats or ["other"]
    except Exception as exc:  # noqa: BLE001
        log(f"failure category skipped: {type(exc).__name__}: {exc}")


REMOTE_Q = Path("/autodl-fs/data/rss/hosts/C/exportq")


def remote_export(twin: Path, out: Path, logs: Path) -> dict | None:
    """Ask C's exportd to run this export + gates (2026-11-06). None: do it here instead."""
    try:
        if time.time() - float((REMOTE_Q / "heartbeat").read_text()) > 120:
            return None
    except (OSError, ValueError):
        return None
    name = f"{twin.resolve().name}.{int(time.time())}"
    shutil.rmtree(out, ignore_errors=True)
    req = REMOTE_Q / f"{name}.req.json"; tmp = REMOTE_Q / f"{name}.req.tmp"
    tmp.write_text(json.dumps({"twin": str(twin.resolve()), "out": str(out.resolve()), "logs": str(logs.resolve())}))
    tmp.rename(req)
    t0 = time.time(); done = REMOTE_Q / f"{name}.done.json"
    while True:
        if done.exists():
            res = json.loads(done.read_text()); done.unlink(missing_ok=True)
            if "service_error" in res or (res.get("export") or {}).get("exit") not in (0, 1):
                log(f"{twin.name}: C's export failed ({res.get('service_error') or (res.get('export') or {}).get('exit')}); exporting here")
                return None
            return res
        if req.exists() and time.time() - t0 > 180:  # never claimed: take it back and do it here
            try:
                req.unlink(); return None
            except OSError:
                pass  # claimed just now
        if time.time() - t0 > 4 * 3600:
            return None
        time.sleep(10)


def isaac_export(twin: Path, out: Path, gpu: int, logs: Path) -> dict:
    if os.environ.get("RSS_REMOTE_EXPORT") == "1":
        res = remote_export(twin, out, logs)
        if res is not None:
            return res
    env = base_env(gpu)
    env["PYTHONPATH"] = f"{PIPE}:{REPO}"
    res = {}
    # Building a scene that loads a USD asset goes through usd-core's UsdPhysics parser, which crashes
    # intermittently in native code (segfault): retry a crash, keep a real failure (exit 1 = validator).
    for attempt in range(3):
        if attempt:
            shutil.rmtree(out, ignore_errors=True)  # nothing of a crashed attempt carries over
        res["export"] = run([str(PY), "-m", "rss_isaac_export", str(twin), "--out", str(out), "--settle",
                             str(SETTLE_STEPS)], cwd=REPO, env=env, log_path=logs / "isaac_export.log", timeout=1200)
        res["export"]["attempts"] = attempt + 1
        # exit 1 is the validator's verdict only when it wrote validation.json; an exception before that (D after
        # 2026-11-04: SuperDex init, articulated reset slices -- the same scene exported fine when re-run) is a
        # crash like any other: run the export again before an agent is sent to repair a scene that is fine
        if res["export"]["exit"] == 0 or (res["export"]["exit"] == 1 and (out / "validation.json").exists()):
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


def final_check(twin: Path, env: dict, port: int) -> dict:
    """``./ctl check`` after the agent, made to run: a quarter of the batch's checks never did (the page had died,
    or was mid-rebuild), and those scenes went to export unmeasured. Bring the page back or wait for it, then check
    with the same longer rest window the agent was held to."""
    res = {}
    res_down = False
    for _ in range(3):
        res = ctl_json(twin, ["check", "--steps", str(CHECK_STEPS)], env, timeout=900)
        err = str(res.get("error") or "")
        if not err:
            if res_down and isinstance(res, dict):
                res["page_was_down"] = True
            return res
        if "no server" in err or "the server at" in err:
            res_down = True  # 2026-11-09: the page had died during the session (recorded as page_was_down)
            ctl_json(twin, ["up", "--port", str(port), "--timeout", "600"], env, timeout=700)
        else:  # rebuilding or rendering: let it finish
            ctl_json(twin, ["status", "--wait"], env, timeout=900)
    if res_down and isinstance(res, dict):
        res["page_was_down"] = True
    return res


def kill_pages(twin: Path) -> None:
    """Stop every page serving this twin's scene.py (``ctl quit`` reaches only the one its socket names)."""
    p = subprocess.run(["pgrep", "-f", "--", f"--scene {twin}/scene.py"], capture_output=True, text=True)
    for pid in p.stdout.split():
        try:
            os.kill(int(pid), signal.SIGTERM)
        except (ProcessLookupError, ValueError):
            pass
    time.sleep(10)
    p = subprocess.run(["pgrep", "-f", "--", f"--scene {twin}/scene.py"], capture_output=True, text=True)
    for pid in p.stdout.split():
        try:
            os.kill(int(pid), signal.SIGKILL)
        except (ProcessLookupError, ValueError):
            pass


FIDELITY_MODES = ("build", "fresh")  # the minimum-effort continuation: builds only, never a repair or retrofit
MAX_FIDELITY_CONTINUATIONS = int(os.environ.get("RSS_FIDELITY_CONTINUATIONS", "4"))
FIDELITY_MIN_LEFT = 480  # s: less than this left before the deadline is not worth a continuation


def claude_session_id(path: Path, offset: int) -> str | None:
    """The session id of this run's events in agent.jsonl (from byte ``offset``), for ``claude --resume``."""
    try:
        with open(path, "rb") as f:
            f.seek(offset)
            lines = f.read().decode(errors="replace").splitlines()
    except OSError:
        return None
    sid = None
    for line in lines:
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if isinstance(ev, dict) and isinstance(ev.get("session_id"), str):
            sid = ev["session_id"]
    return sid


def run_agent(name: str, agent: str, key_home: Path | None, twin: Path, env: dict, logs: Path, prompt: str,
              deadline: float, mode: str | None = None) -> list[dict]:
    """The agent's session(s) up to the deadline. An error exit before delivering is restarted (RESUME_NOTE, at
    most MAX_RESTARTS). A build/fresh session that stops early without the minimum fidelity effort (fidelity.
    shortfall: < 4 compare rounds, no FIDELITY.md, unmatched rows) is continued in the same twin (2026-11-07):
    Claude resumes its own session with the short note; other agents get the note before the full prompt."""
    runs = []
    restarts = conts = 0
    text, kind = prompt, "first"
    resume_sid, no_resume, last_mark = None, False, None
    while True:
        cmd, aenv = agent_command(agent, key_home, twin, dict(env), logs)
        if resume_sid:
            cmd = [*cmd, "--resume", resume_sid]
        # AutoDL cannot reach the OpenAI API: there RSS_CODEX_PROXY names an HTTPS proxy (a reverse tunnel to an
        # allow-listed proxy on the laptop). Only the agent gets it; pages, ctl and Isaac talk to localhost.
        if os.environ.get("RSS_CODEX_PROXY"):
            aenv.update(HTTPS_PROXY=os.environ["RSS_CODEX_PROXY"], HTTP_PROXY=os.environ["RSS_CODEX_PROXY"],
                        NO_PROXY="localhost,127.0.0.1,::1", no_proxy="localhost,127.0.0.1,::1")
        jl = logs / "agent.jsonl"
        offset = jl.stat().st_size if jl.exists() else 0
        r = run(cmd, cwd=twin, env=aenv, log_path=jl,
                timeout=max(60.0, deadline - time.time()), stdin_text=text)
        r["kind"] = kind
        if resume_sid:
            r["resumed_session"] = True
        runs.append(r)
        claude_failed = False
        sid = None
        if agent == "claude":
            try:
                s = claude_run_summary(jl, offset)
                r.update({k: s[k] for k in ("usage", "cost_usd", "num_turns", "result_subtype", "is_error",
                                            "api_error") if k in s})
                if s.get("last_message"):
                    (logs / "agent_last_message.txt").write_text(s["last_message"])
                if s.get("api_error"):
                    # one JSON line in the agent's log in the shape the watcher's error grep matches
                    with open(jl, "a") as f:
                        f.write(json.dumps({"type": "rss_runner", "agent": "claude",
                                            "status": 429 if "429" in s["api_error"] or "rate" in s["api_error"].lower() else 529,
                                            "note": "Claude API error (rate limit / overload / auth)",
                                            "error": s["api_error"][:300]}) + "\n")
                    log(f"{name}: claude API error after {r['seconds']:.0f} s: {s['api_error'][:200]}")
                claude_failed = bool(s.get("is_error")) or "usage" not in s
                sid = claude_session_id(jl, offset)
            except Exception as exc:  # noqa: BLE001  bookkeeping only
                log(f"{name}: claude run summary skipped: {type(exc).__name__}: {exc}")
            if resume_sid and claude_failed and not r["timed_out"] and r["seconds"] < 120 \
                    and deadline - time.time() > FIDELITY_MIN_LEFT:
                # the resume itself failed (session not found, ...): the same continuation in a fresh session
                log(f"{name}: claude --resume failed after {r['seconds']:.0f} s; continuing in a fresh session")
                no_resume, resume_sid = True, None
                text = text + "\n\n" + prompt
                continue
        delivered = (twin / "task.json").exists() and (twin / "REPORT.md").exists() \
            and (twin / "REPORT.md").stat().st_size > 300
        # An agent that stops with an error (an API or network failure) before delivering, with time left,
        # is started again on the same folder; a clean exit or the deadline ends the session.
        # (Claude Code can exit 0 with an error result: that counts as an error.)
        if not (r["timed_out"] or (r["exit"] == 0 and not claude_failed) or delivered
                or deadline - time.time() < 300):
            try:  # Azure refuses this clip's images: restarting cannot help (2026-11-06)
                if "content policy violation" in (logs / "agent.jsonl").read_text(errors="replace")[-20000:]:
                    r["content_blocked"] = True
                    log(f"{name}: Azure's content filter blocks this clip's images; not restarting")
                    break
            except OSError:
                pass
            if restarts >= MAX_RESTARTS:
                break
            restarts += 1
            log(f"{name}: agent exited {r['exit']} after {r['seconds']:.0f} s without delivering; restarting")
            text, kind, resume_sid = RESUME_NOTE.format(minutes=int((deadline - time.time()) / 60)) + prompt, \
                "restart", None
            continue
        # Minimum effort (user rule 2026-11-07): the hour is for physics and fidelity together. A build that stops
        # before its deadline with < 4 compare rounds, no FIDELITY.md or unmatched rows in it is continued.
        if fidelity is None or mode not in FIDELITY_MODES or r["timed_out"]:
            break
        left = deadline - time.time()
        if left < FIDELITY_MIN_LEFT:
            break
        try:
            why = fidelity.shortfall(twin)
            mark = fidelity.progress_mark(twin)
        except Exception as exc:  # noqa: BLE001
            log(f"{name}: fidelity check skipped: {type(exc).__name__}: {exc}")
            break
        if not why:
            break
        if conts >= MAX_FIDELITY_CONTINUATIONS:
            log(f"{name}: stopped early again after {conts} fidelity continuations; not continuing ({'; '.join(why)[:200]})")
            break
        if conts and mark == last_mark:  # no new compare, FIDELITY.md and scene.py untouched since the last one
            log(f"{name}: the last fidelity continuation changed nothing; not continuing")
            break
        last_mark = mark
        conts += 1
        note = fidelity.continuation_note(twin, why, int(left / 60),
                                          time.strftime("%H:%M:%S %Z", time.localtime(deadline)), now())
        log(f"{name}: agent stopped with {left / 60:.0f} min left: {'; '.join(why)[:300]}; fidelity continuation {conts}")
        kind = "fidelity_continuation"
        if agent == "claude" and sid and not no_resume:
            resume_sid, text = sid, note
        else:
            resume_sid, text = None, note + "\n" + prompt
    return runs


def attempt(job: dict, agent: str, key_home: Path | None, gpu: int, port: int, mode: str, failure: dict | None,
            logs: Path, result: Path) -> dict:
    """One build of the twin: ``build`` (the first), ``fresh`` (a clean folder) or ``repair`` (the same folder,
    told what failed). Exports and gates it into ``result/isaac``. Returns the attempt's record."""
    name = f"{job['scene_id']}__{agent}"
    twin = LIVE / "twins" / name
    env = base_env(gpu)
    rec: dict = {"mode": mode, "started_at": now()}
    brief = ""
    if mode in ("build", "fresh"):
        src = SOURCES / job["scene_id"]
        brief = previous_brief(mode, twin, result, failure, src)
        if mode == "fresh":
            ctl_json(twin, ["quit"], env, timeout=60)
            kill_pages(twin)
        shutil.rmtree(twin, ignore_errors=True)
        refs = ["--ref", str(src / "clip.mp4")]
        if (src / "camera.json").exists():
            refs += ["--ref", str(src / "camera.json")]
        rec["new"] = ctl_json(LIVE, ["new", name, *refs], env, timeout=120)
        if not rec["new"].get("ok"):
            rec["outcome"] = "new failed"
            return rec
        (twin / "job.json").write_text(json.dumps(job, indent=2, ensure_ascii=False))
        if brief:
            (twin / "PREVIOUS_ATTEMPTS.md").write_text(brief)
    t0 = time.time()
    for _ in range(3):  # a native crash on start up is retried; a scene that cannot build fails all three
        rec["up"] = ctl_json(twin, ["up", "--port", str(port), "--timeout", "600"], env, timeout=700)
        if "error" not in rec["up"] or "already" in str(rec["up"].get("error")):
            break
        # An `up` that timed out leaves its page still starting; another `up` would start a second one beside it
        # (EM1-1274 ran two pages, one orphaned, for the whole repair). Stop every page on this folder first.
        kill_pages(twin)
    rec["up_seconds"] = round(time.time() - t0, 1)
    if "error" in rec["up"] and "already" not in str(rec["up"].get("error")):
        rec["outcome"] = "page did not come up"
        return rec
    try:  # 2026-11-09: the agent restarts a crashed page on this port (prompt.md, step 1)
        (twin / ".page_port").write_text(str(port))
    except OSError:
        pass
    seconds = AGENT_SECONDS
    if mode == "repair":
        # 150782's page took 10 min to come up and 17 per rebuild: a 30-min repair verified one edit, not its last
        seconds = REPAIR_SECONDS_SLOW if rec.get("up_seconds", 0) > 300 else REPAIR_SECONDS
    deadline = time.time() + seconds
    rec["deadline"] = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(deadline))
    prompt = prepare_prompt(job, twin, deadline)
    if mode == "repair" and (failure or {}).get("fidelity_objects") and fidelity is not None:
        # Isaac passed, the eval object checklist did not (2026-11-07): a repair that adds what is missing
        prompt = fidelity.FIDELITY_REPAIR_PROMPT.format(
            report=fidelity.gate_text(failure["fidelity_objects"]),
            deadline=time.strftime("%H:%M:%S %Z", time.localtime(deadline)), minutes=int(seconds / 60)) + prompt
    elif mode == "repair":
        prompt = retry.REPAIR_PROMPT.format(
            report=retry.failure_report(result / "isaac"), why=failure.get("why", ""),
            deadline=time.strftime("%H:%M:%S %Z", time.localtime(deadline)), minutes=int(seconds / 60)) + prompt
    if brief:
        prompt = brief + "\n\n" + prompt
        rec["previous_brief_chars"] = len(brief)
    (logs / f"prompt_{mode}.txt").write_text(prompt)
    log(f"{name}: {mode} with {agent} on gpu {gpu} port {port}, deadline {rec['deadline']}")
    runs = run_agent(name, agent, key_home, twin, env, logs, prompt, deadline, mode=mode)
    rec["agent_runs"] = runs
    rec["agent_run"] = {"exit": runs[-1]["exit"], "timed_out": runs[-1]["timed_out"],
                        "seconds": round(sum(r["seconds"] for r in runs), 1),
                        "restarts": sum(r.get("kind") == "restart" for r in runs), "sessions": len(runs)}
    rec["fidelity_continuations"] = sum(r.get("kind") == "fidelity_continuation" for r in runs)
    try:
        rec["fidelity_rounds"] = fidelity.compare_rounds(twin) if fidelity is not None else None
    except Exception:  # noqa: BLE001
        rec["fidelity_rounds"] = None
    rec["check"] = final_check(twin, env, port)
    rec["lint"] = run_lint(twin, env, logs)  # advisory: twin/lint.json, never a gate
    ctl_json(twin, ["quit"], env, timeout=60)
    # A page busy in a long check or render ignores quit and ran on through the export (reka 7bf0b61c: 2 h)
    kill_pages(twin)
    rec["deliverables"] = deliverables(twin)
    shutil.rmtree(result / "isaac", ignore_errors=True)
    rec["isaac"] = isaac_export(twin, result / "isaac", gpu, logs)
    importlib.reload(retry)  # retry.py is edited while the batch runs: each verdict uses the file on disk
    rec["verdict"] = retry.classify(result / "isaac")
    rec["outcome"] = "finished early" if not rec["agent_run"]["timed_out"] else "hit the time cap"
    apply_fidelity(job, twin, rec)
    tag_failure(rec["verdict"], result / "isaac", rec)
    return rec


def apply_fidelity(job: dict, twin: Path, rec: dict) -> None:
    """rec["fidelity"]: FIDELITY.md's table and the compare rounds (advisory, every scene). For an eval rebuild (its
    brief names the eval package's object list) also the object checklist gate: a twin that passed Isaac but misses
    a task object or built a rigid object soft gets a failing verdict, failure_category "fidelity_objects" --
    "local" (a fidelity repair adds what is missing) or "scene_wide" for rigid-built-soft (a fresh build: a repair
    may not change a soft thing's kind). Never raises."""
    if fidelity is None:
        return
    try:
        rec["fidelity"] = fidelity.advisory(twin)
        info = fidelity.eval_objects(SOURCES / job["scene_id"], twin)
        if info is None:
            return
        lint = rec.get("lint") or {}
        fresh = not any(lint.get(k) for k in ("no_lint_json", "error", "skipped", "timed_out"))
        ents = fidelity.scene_entities(twin, lint_fresh=fresh)
        g = fidelity.object_gate(info, ents, fidelity.read_fidelity(twin))
        g.update(eval=info.get("eval"), eval_id=info.get("id"), object_list_truncated=info.get("truncated"))
        rec["fidelity"].update(gated=True, objects=g)
        v = rec.get("verdict") or {}
        name = twin.name
        if not g["fail"]:
            log(f"{name}: eval object checklist passed ({g['n_objects']} objects, {g['n_entities']} entities, "
                f"{g['entity_source']})")
            return
        if v.get("class") == "pass":
            keep = {k: g[k] for k in ("missing", "count_short", "rigid_as_soft", "why", "entity_source")}
            rec["verdict"] = dict(v, **{"class": "local",  # rigid-built-soft too: a targeted repair (2026-11-07)
                                        "why": f"object checklist failed (Isaac passed): {g['why']}",
                                        "isaac_class": "pass", "fidelity_objects": keep})
            log(f"{name}: eval object checklist FAILED: {g['why'][:300]}")
        else:  # a physics failure goes to repair/rebuild as before; the checklist is noted
            v["fidelity_objects_advisory"] = g["why"]
    except Exception as exc:  # noqa: BLE001
        log(f"{twin.name}: fidelity check skipped: {type(exc).__name__}: {exc}")


def write_fidelity_marker(status: dict, result: Path) -> None:
    """The kept attempt failed the eval object checklist: results/<name>/NEEDS_REVIEW.md (the eval labels never
    count such a rebuild as a replacement). Not a review step: nothing waits on it."""
    try:
        atts = status.get("attempts") or []
        k = status.get("kept_attempt", len(atts) - 1)
        v = (atts[k].get("verdict") if atts and isinstance(k, int) and 0 <= k < len(atts) else None) or {}
        fo = v.get("fidelity_objects")
        if not fo:
            return
        (result / "NEEDS_REVIEW.md").write_text(
            f"# NEEDS REVIEW ({status.get('name')})\n\nWritten {now()} by the runner's eval object checklist "
            "(rule of 2026-11-07). The twin passed the Isaac check, but every attempt failed the checklist against "
            "the eval package's object list, so this rebuild does not replace the eval scene.\n\n"
            f"- Kept attempt: {k}\n- Problem: {fo.get('why')}\n- Missing: {', '.join(fo.get('missing') or []) or '-'}\n"
            f"- Rigid objects built soft: {json.dumps(fo.get('rigid_as_soft') or [], ensure_ascii=False)}\n"
            f"- Too few: {json.dumps(fo.get('count_short') or [], ensure_ascii=False)}\n")
        status["needs_review"] = "object checklist failed"
        log(f"{status.get('name')}: NEEDS_REVIEW.md written (object checklist)")
    except Exception as exc:  # noqa: BLE001
        log(f"{status.get('name')}: fidelity marker skipped: {type(exc).__name__}: {exc}")


LESSONS = """Lessons from scenes that failed the gates before (apply them while building, not after):
- Isaac needs about 1 mm between touching soft pieces. The construction settle re-packs soft layers to the solver's own
  contact distance, so spacing goes in the contact settings (VBD particle_self_contact_radius ~1.1 mm, margin ~1.5x,
  layer pitch to match), not only in authored positions.
- Soft meshes made of long sliver triangles or very fine triangles (edges under ~1 mm) get crushed and thrown: use
  coarse, evenly shaped meshes (edges of ~1.5 mm or more).
- Rigid parts end up slightly inside cloth after the settle and are pushed out in Isaac; a shape that can roll then
  rolls away. Model the part as it really is (a bolt with its head, a flat-sided part) so it rests stably.
- Stacks and bundles authored too close interleave: give them real clearance. Nothing may start inside another thing.
- A part balanced on an edge or a point tips over: rest it the way the clip shows it resting.
- Never fix motion by making a free thing static, fixed or kinematic, or by deleting it.
- Run ./ctl check and the Isaac check (isaac_try_c.sh) on each group of things as you place it, not only at the end."""


def previous_brief(mode: str, twin: Path, result: Path, failure: dict | None, src: Path) -> str:
    """The brief for a fresh build of a clip that was built before and failed (2026-11-06)."""
    parts = []
    if mode == "fresh":
        why = (failure or {}).get("why", "")
        try:
            if (failure or {}).get("fidelity_objects") and fidelity is not None:  # Isaac passed; the checklist failed
                rep = fidelity.gate_text(failure["fidelity_objects"])
            else:
                rep = retry.failure_report(result / "isaac")
        except Exception as exc:  # noqa: BLE001
            rep = f"(no report: {exc})"
        old = ""
        try:
            old = (twin / "REPORT.md").read_text(errors="replace")[:3000]
        except OSError:
            pass
        parts.append("PREVIOUS ATTEMPT IN THIS JOB. This clip was just built and the result failed the delivery gates"
                     f" ({why}). You start a fresh scene, but do not repeat what went wrong.\n\nWhat failed in Isaac:\n"
                     + rep + ("\n\nWhat the earlier agent reported (its own REPORT.md):\n" + old if old else ""))
    else:
        f = src / "previous_attempts.md"
        if f.exists():
            parts.append(f.read_text(errors="replace")[:6000])
    if not parts:
        return ""
    return "\n\n".join(parts) + "\n\n" + LESSONS + "\n\n(This brief is also in PREVIOUS_ATTEMPTS.md in your folder.)"


def save_attempt(name: str, k: int, result: Path) -> Path:
    """Keep attempt k's twin folder and export outside results/ (results/ goes to the NAS whole)."""
    dst = ATTEMPTS / name / str(k)
    shutil.rmtree(dst, ignore_errors=True)
    dst.mkdir(parents=True)
    twin = LIVE / "twins" / name
    # An agent that ran Isaac itself leaves a Kit runtime in run/ (019ff5d4: an unreadable screenshots dir there made
    # copytree raise and the whole job died without a status). Runtime caches are not the twin: skip them, and copy
    # what can be read rather than fail the job.
    skip = shutil.ignore_patterns("*.sock", "*isaac_runtime*", "*kit_cache*", "*.nv", "ov_cache", "ComputeCache")
    for src, sub in ((twin, "twin"), (result / "isaac", "isaac")):
        if src.exists():
            try:
                shutil.copytree(src, dst / sub, symlinks=True, ignore=skip)
            except shutil.Error as exc:
                log(f"{name}: attempt {k} copy skipped {len(exc.args[0])} unreadable file(s) in {sub}")
    return dst


def restore_attempt(name: str, k: int, result: Path) -> None:
    src = ATTEMPTS / name / str(k)
    twin = LIVE / "twins" / name
    if (src / "twin").exists():
        shutil.rmtree(twin, ignore_errors=True)
        shutil.copytree(src / "twin", twin, symlinks=True)
    if (src / "isaac").exists():
        shutil.rmtree(result / "isaac", ignore_errors=True)
        shutil.copytree(src / "isaac", result / "isaac", symlinks=True)


def next_mode(verdict: dict, last_mode: str) -> str:
    """A local failure gets one repair in place; a scene-wide one, or a repair that did not fix it, a fresh build."""
    if verdict.get("class") == "local" and last_mode != "repair" and not verdict.get("guard_violations"):
        return "repair"
    return "fresh"


def improve(job: dict, agent: str, key_home: Path | None, gpu: int, port: int, status: dict, result: Path,
            logs: Path, first: dict, start_k: int = 0) -> None:
    """Retry a failed twin (repair or rebuild) up to MAX_RETRIES times; keep the best attempt in place."""
    name = status["name"]
    records = [first]
    save_attempt(name, start_k, result)
    try:
        t0 = datetime.datetime.strptime(status.get("started_at", ""), "%Y-%m-%dT%H:%M:%S%z").timestamp()
    except ValueError:
        t0 = time.time()
    # an export that did not produce a report is the exporter's failure, not the twin's: no rebuild for it
    while (records[-1].get("verdict") or {}).get("class") in ("local", "scene_wide") and len(records) <= MAX_RETRIES:
        prev = records[-1]
        if "content policy violation" in ((logs / "agent.jsonl").read_text(errors="replace")[-20000:]
                                          if (logs / "agent.jsonl").exists() else ""):
            status["content_blocked"] = True
            log(f"{name}: content-filter blocked: no repair or rebuild")
            break
        mode = next_mode(prev["verdict"], prev["mode"])
        spent = time.time() - t0
        nxt = REPAIR_SECONDS if mode == "repair" else AGENT_SECONDS
        if spent + nxt > JOB_BUDGET_SECONDS:
            status["budget_stopped"] = {"spent_s": round(spent), "next": mode, "budget_s": JOB_BUDGET_SECONDS}
            log(f"{name}: time budget: {spent / 60:.0f} min spent, a {mode} ({nxt // 60} min) would pass "
                f"{JOB_BUDGET_SECONDS // 60} min; keeping the best attempt")
            break
        before = None
        if mode == "repair":
            before = (retry.body_kinds(result / "isaac" / "scene.usda", str(PY), base_env(gpu)),
                      retry._load(result / "isaac" / "manifest.json"))
        log(f"{name}: attempt {len(records)} failed ({prev['verdict']['class']}: {prev['verdict']['why']}); {mode}")
        rec = attempt(job, agent, key_home, gpu, port, mode, prev["verdict"], logs, result)
        if mode == "repair" and "verdict" in rec:
            after = (retry.body_kinds(result / "isaac" / "scene.usda", str(PY), base_env(gpu)),
                     retry._load(result / "isaac" / "manifest.json"))
            ch = []
            _fo = (prev.get("verdict") or {}).get("fidelity_objects") or {}
            _allow = {str(b).split(" (")[0] for x in (_fo.get("rigid_as_soft") or []) for b in (x.get("built_as") or [])}
            v = retry.guard(before[0], after[0], before[1], after[1], twin=LIVE / "twins" / name, changes=ch,
                            allow_rigid=_allow)
            if ch:  # removals/softening within the user-approved bounds (2026-11-06): recorded, not a rule break
                rec["verdict"]["repair_changes"] = ch
                log(f"{name}: repair changes within the rules: {'; '.join(ch)[:300]}")
            if v:
                rec["verdict"]["guard_violations"] = v
                log(f"{name}: repair broke the rules: {'; '.join(v)[:300]}")
        records.append(rec)
        if "verdict" not in rec:
            if mode == "repair":  # the page would not start on the old folder: rebuild it instead
                rec["verdict"] = {"class": "scene_wide", "why": f"repair could not start: {rec.get('outcome')}",
                                  "no_attempt": True}
                tag_failure(rec["verdict"], None, rec)
                continue
            break
        save_attempt(name, start_k + len(records) - 1, result)
    scored = [(retry.rank(r["verdict"]), k) for k, r in enumerate(records)
              if "verdict" in r and not r["verdict"].get("no_attempt")]
    best = min(scored)[1] if scored else len(records) - 1
    if best != len(records) - 1:
        restore_attempt(name, start_k + best, result)
    status["attempts"] = [{k: r.get(k) for k in ("mode", "started_at", "deadline", "agent_run", "verdict", "outcome",
                                                 "fidelity_rounds", "fidelity_continuations")}
                          for r in records]
    status["kept_attempt"] = start_k + best
    for k in ("check", "deliverables", "isaac", "agent_run", "fidelity", "fidelity_rounds", "fidelity_continuations"):
        if k in records[best]:
            status[k] = records[best][k]
    status["outcome"] = records[best].get("outcome", status.get("outcome"))
    # The agent cannot always verify its last edit before its time is up; the gates did. Say so in the report.
    report = LIVE / "twins" / name / "REPORT.md"
    if report.exists() and len(records) > 1:
        lines = ["", "## Gate result (runner)", "",
                 f"Attempts: {', '.join(r['mode'] for r in records)}; kept attempt {best} ({records[best]['mode']}).", ""]
        for k, r in enumerate(records):
            v = r.get("verdict") or {}
            lines.append(f"- {k} {r['mode']}: {v.get('class')} -- {v.get('why')}"
                         + (f"; rule breaks: {'; '.join(v['guard_violations'])}" if v.get("guard_violations") else ""))
        with open(report, "a") as f:
            f.write("\n".join(lines) + "\n")


def do_job(job: dict, agent: str, key_home: Path | None, gpu: int, port: int) -> None:
    name = f"{job['scene_id']}__{agent}"
    result = RESULTS / name
    if (result / "status.json").exists():
        return
    logs = LOGS / name
    shutil.rmtree(logs, ignore_errors=True)
    logs.mkdir(parents=True)
    shutil.rmtree(result, ignore_errors=True)  # a job cut short starts clean
    result.mkdir(parents=True)
    status = {"name": name, "scene_id": job["scene_id"], "clip_id": job["clip_id"], "agent": agent,
              "model": os.environ.get("RSS_GEMINI_MODEL", "gemini-4-carbon") if agent == "gemini"
              else f"claude ({CLAUDE_MODEL}, Claude Code CLI)" if agent == "claude" else "codex (CODEX_HOME config)",
              "codex_key": key_home.name if key_home else None, "gpu": gpu, "port": port,
              "material": job.get("material"), "started_at": now()}
    t_start = time.time()
    first = attempt(job, agent, key_home, gpu, port, "build", None, logs, result)
    for k in ("new", "up", "deadline", "agent_runs", "agent_run", "check", "deliverables", "isaac", "outcome",
              "fidelity", "fidelity_rounds", "fidelity_continuations"):
        if k in first:
            status[k] = first[k]
    if "verdict" in first and RETRIES_ON:
        improve(job, agent, key_home, gpu, port, status, result, logs, first)
    elif "verdict" in first:
        status["attempts"] = [{"mode": "build", "verdict": first["verdict"],
                               "fidelity_rounds": first.get("fidelity_rounds"),
                               "fidelity_continuations": first.get("fidelity_continuations")}]
    write_fidelity_marker(status, result)
    finish(status, result, t_start)


def redo_failed(name: str, agent: str, key_home: Path | None, gpu: int, port: int) -> None:
    """A twin that finished before retries existed and failed the gates: run the retry ladder on it now. Its
    status.json is moved aside while it runs (the scene is in progress again) and rewritten at the end."""
    result = RESULTS / name
    old = json.loads((result / "status.json").read_text())
    job = json.loads((SOURCES / old["scene_id"] / "job.json").read_text())
    (result / "status.json").rename(result / "status.prev.json")
    logs = LOGS / name
    logs.mkdir(parents=True, exist_ok=True)
    t_start = time.time()
    status = dict(old, gpu=gpu, port=port, retried_at=now())
    # Re-export first with today's exporter: the fixes since may pass it with no agent at all.
    shutil.rmtree(result / "isaac", ignore_errors=True)
    isaac = isaac_export(LIVE / "twins" / name, result / "isaac", gpu, logs)
    first = {"mode": "build", "verdict": retry.classify(result / "isaac"), "outcome": old.get("outcome"),
             **{k: old[k] for k in ("check", "deliverables", "agent_run") if k in old}, "isaac": isaac}
    status["isaac"] = isaac
    log(f"{name}: re-exported: {first['verdict']['class']} ({first['verdict']['why']})")
    improve(job, agent, key_home, gpu, port, status, result, logs, first)
    write_fidelity_marker(status, result)
    status["total_seconds"] = round(old.get("total_seconds", 0) + time.time() - t_start, 1)
    status["finished_at"] = now()
    record_failure_category(status, result)
    (result / "status.json").write_text(json.dumps(status, indent=2, ensure_ascii=False))
    kept = status["attempts"][status["kept_attempt"]] if status.get("attempts") else {}
    log(f"{name}: retried, kept attempt {status.get('kept_attempt')}: {(kept.get('verdict') or {}).get('class')}")


RETROFIT_SECONDS = int(os.environ.get("RSS_RETROFIT_SECONDS", "1800"))  # per retrofit session; lanes may set it (2026-11-06)


def retrofit_prompt(row: dict, deadline: float, seconds: int) -> str:
    text = (PIPE / "runner" / "prompt_mechanisms.md").read_text()
    rules = text.split("## Retrofit repair prompt")[0].split("\n", 1)[1].strip()
    retro = text.split("## Retrofit repair prompt", 1)[1].split("\n", 1)[1].strip()
    retro = retro.format(mechanisms_hint=row.get("mechanisms_hint") or row.get("mechanisms") or "a join",
                         instruction=row.get("instruction", ""), minutes=int(seconds / 60),
                         deadline=time.strftime("%H:%M:%S %Z", time.localtime(deadline)))
    return retro + "\n\nThe join rules:\n" + rules + "\n"


def do_retrofit(row: dict, agent: str, key_home: Path | None, gpu: int, port: int) -> None:
    """Retrofit a delivered twin: its folder (from the NAS, under sources/<id>/twin) gets the joins its task operates,
    nothing else; then the same export and gates as a build. The original scene.py/task.json/REPORT.md are kept in
    result/orig and the change in result/retrofit.diff, for review before anything is delivered."""
    sid = row["scene_id"]
    name = f"{sid}__{agent}"
    result, logs, twin = RESULTS / name, LOGS / name, LIVE / "twins" / name
    if (result / "status.json").exists():
        return
    shutil.rmtree(logs, ignore_errors=True)
    logs.mkdir(parents=True)
    shutil.rmtree(result, ignore_errors=True)
    (result / "orig").mkdir(parents=True)
    kill_pages(twin)
    shutil.rmtree(twin, ignore_errors=True)
    shutil.copytree(SOURCES / sid / "twin", twin, ignore=shutil.ignore_patterns("run"), symlinks=True)
    for f in ("scene.py", "task.json", "REPORT.md"):
        if (twin / f).exists():
            shutil.copy2(twin / f, result / "orig" / f)
    status = {"name": name, "scene_id": sid, "mode": "retrofit", "agent": agent,
              "codex_key": key_home.name if key_home else None, "gpu": gpu, "port": port,
              "retrofit": row, "started_at": now()}
    t_start = time.time()
    env = base_env(gpu)
    for _ in range(3):
        status["up"] = ctl_json(twin, ["up", "--port", str(port), "--timeout", "600"], env, timeout=700)
        if "error" not in status["up"] or "already" in str(status["up"].get("error")):
            break
        kill_pages(twin)
    if "error" in status["up"] and "already" not in str(status["up"].get("error")):
        status["outcome"] = "page did not come up"
        finish(status, result, t_start)
        return
    deadline = time.time() + RETROFIT_SECONDS
    status["deadline"] = time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(deadline))
    prompt = retrofit_prompt(row, deadline, RETROFIT_SECONDS)
    (logs / "prompt_retrofit.txt").write_text(prompt)
    log(f"{name}: retrofit with {agent} on gpu {gpu} port {port}, deadline {status['deadline']}")
    runs = run_agent(name, agent, key_home, twin, env, logs, prompt, deadline)
    status["agent_run"] = {"exit": runs[-1]["exit"], "timed_out": runs[-1]["timed_out"],
                           "seconds": round(sum(r["seconds"] for r in runs), 1), "restarts": len(runs) - 1}
    status["check"] = final_check(twin, env, port)
    status["lint"] = run_lint(twin, env, logs)  # advisory: twin/lint.json, never a gate
    ctl_json(twin, ["quit"], env, timeout=60)
    kill_pages(twin)
    status["deliverables"] = deliverables(twin)
    diff = subprocess.run(["diff", "-u", str(result / "orig" / "scene.py"), str(twin / "scene.py")],
                          capture_output=True, text=True).stdout
    diff += subprocess.run(["diff", "-u", str(result / "orig" / "task.json"), str(twin / "task.json")],
                           capture_output=True, text=True).stdout
    (result / "retrofit.diff").write_text(diff)
    status["changed_lines"] = sum(1 for l in diff.splitlines() if l[:1] in "+-" and l[:3] not in ("+++", "---"))
    status["isaac"] = isaac_export(twin, result / "isaac", gpu, logs)
    importlib.reload(retry)
    status["verdict"] = retry.classify(result / "isaac")
    status["outcome"] = "finished early" if not runs[-1]["timed_out"] else "hit the time cap"
    finish(status, result, t_start)


def record_failure_category(status: dict, result: Path) -> None:
    """status["failure_category"] (None for a pass) and, when there is one, status["verdict"] (the kept attempt's)
    with failure_category/failure_categories: what the digest groups by. A label only: never raises."""
    try:
        v = status.get("verdict")  # a retrofit's own
        atts = status.get("attempts") or []
        k = status.get("kept_attempt", len(atts) - 1)
        if atts and isinstance(k, int) and 0 <= k < len(atts) and atts[k].get("verdict"):
            v = status["verdict"] = dict(atts[k]["verdict"])  # the kept attempt's (a retried status's old one is stale)
        if v is not None:
            tag_failure(v, result / "isaac", status)
            status["failure_category"] = v.get("failure_category")
        else:  # no attempt reached a verdict (the page never came up, ...)
            cats = failure_categories({"class": None}, None, status)
            status["failure_category"] = cats[0] if cats else "other"
            status["failure_categories"] = cats or ["other"]
    except Exception as exc:  # noqa: BLE001
        log(f"{status.get('name')}: failure category skipped: {type(exc).__name__}: {exc}")


def finish(status: dict, result: Path, t_start: float) -> None:
    record_failure_category(status, result)
    if status.get("agent") == "claude":
        try:  # tokens and cost over every session of the job (all attempts and restarts)
            status["claude_usage"] = claude_usage_total(LOGS / status["name"] / "agent.jsonl")
        except Exception as exc:  # noqa: BLE001  bookkeeping only
            log(f"{status.get('name')}: claude usage skipped: {type(exc).__name__}: {exc}")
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


def failed_results(which: str) -> list[tuple[str, str]]:
    """(scene_id, agent) of finished twins whose Isaac gates failed (status.json's isaac fields)."""
    names = [n for n in which.split(",") if n and n != "all"]
    out = []
    for st in sorted(RESULTS.glob("*/status.json")):
        if names and st.parent.name not in names:
            continue
        s = json.loads(st.read_text())
        i = s.get("isaac") or {}
        if "attempts" in s and len(s["attempts"]) > 1:
            continue  # already been through the ladder
        # named twins whose export never produced a report (no_export) are retried too: re-exported with today's
        # exporter, then repaired with the export error (D 2026-11-04: 4 of its first 14 jobs)
        if i.get("isaac_check_ok") is False or i.get("grain_check_ok") is False or (names and i.get("isaac_check_ok") is None):
            out.append((s["scene_id"], s["agent"]))
    return out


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
    ap.add_argument("--agents", default="codex", help="codex (the batch default), codex,gemini, or claude")
    ap.add_argument("--both", action="store_true", help="run every clip with every agent (for comparing them)")
    ap.add_argument("--material", default="rigid")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", default="")
    ap.add_argument("--port-base", type=int, default=8100)
    ap.add_argument("--no-retries", action="store_true", help="no repair or rebuild after a failed gate")
    ap.add_argument("--retrofit", default="", help="instead of the queue: a CSV of delivered twins to retrofit "
                    "(scene_id, instruction, mechanisms_hint); each twin's folder is sources/<scene_id>/twin")
    ap.add_argument("--retry-failed", default="", help="instead of the queue: run the retry ladder on finished "
                    "twins that failed the gates (all, or a comma list of result names)")
    a = ap.parse_args(argv)
    LOGS.mkdir(parents=True, exist_ok=True)
    RESULTS.mkdir(parents=True, exist_ok=True)
    gpus = [int(g) for g in a.gpus.split(",")]
    agents = a.agents.split(",")
    only = [s for s in a.only.split(",") if s]
    global RETRIES_ON
    RETRIES_ON = not a.no_retries
    retro_rows = {}
    if a.retrofit:
        retro_rows = {r["scene_id"]: r for r in csv.DictReader(open(a.retrofit))}
        pending = [(sid, agents[0]) for sid in retro_rows]
    elif a.retry_failed:
        pending = failed_results(a.retry_failed)
    else:
        pending = list(jobs_in_order(Path(a.queue), agents, a.both, a.limit, a.material, only))
    keys = itertools.cycle(CODEX_KEYS)
    claude_keys = itertools.cycle(CLAUDE_KEYS) if CLAUDE_KEYS else None
    if "claude" in agents:
        missing = [k.name for k in CLAUDE_KEYS if not (k.is_file() and k.stat().st_size > 0)]
        if not CLAUDE_KEYS or missing or not Path(CLAUDE_BIN).exists():
            raise SystemExit(f"claude agent: key files missing/empty {missing or '(none set)'} or no CLI at {CLAUDE_BIN}")
    log(f"runner: {len(pending)} jobs, gpus {gpus} x {a.per_gpu}, agents {agents}, both={a.both}")
    warm(gpus)
    slots = [(g, i) for i in range(a.per_gpu) for g in gpus]
    taken: set = set()
    last_refresh = [0.0]

    def refresh() -> None:
        """Queue mode: pick up rows added to queue.csv since start (new segments are queued while the batch runs).
        Called under _lock when no slot has a job ready, at most once a minute."""
        if a.retry_failed or a.retrofit or time.time() - last_refresh[0] < 60:
            return
        last_refresh[0] = time.time()
        have = set(pending) | taken
        try:
            new = [j for j in jobs_in_order(Path(a.queue), agents, a.both, a.limit, a.material, only) if j not in have]
        except Exception as exc:  # noqa: BLE001  (a queue.csv mid-write)
            log(f"queue re-read failed: {exc}")
            return
        if new:
            pending.extend(new)
            log(f"queue re-read: {len(new)} new jobs")

    def worker(slot_index: int, gpu: int) -> None:
        while not _stop.is_set():
            try:
                worker_loop(slot_index, gpu)
                return
            except Exception as exc:  # noqa: BLE001 - a slot must outlive any error (a full disk killed 8 at once)
                print(f"{now()} slot {slot_index}: {type(exc).__name__}: {exc}; restarting the slot in 60 s", flush=True)
                time.sleep(60)

    def worker_loop(slot_index: int, gpu: int) -> None:
        port = a.port_base + slot_index
        while not _stop.is_set():
            with _lock:
                job = None
                # Scan; when nothing here can start, re-read queue.csv (new rows) and scan again. (Checking "any
                # pending job has a job.json" first never re-read: finished jobs keep theirs and stay in pending.)
                for scan in (0, 1):
                    if scan:
                        if a.retry_failed or a.retrofit:
                            break
                        refresh()
                    for k, (sid, agent) in enumerate(pending):
                        res = RESULTS / f"{sid}__{agent}"
                        # status.prev.json alone: the retry runner has this twin (redo_failed moves status.json aside)
                        if not a.retry_failed and ((res / "status.json").exists()
                                                   or (res / "status.prev.json").exists()):
                            continue
                        if a.retrofit and (SOURCES / sid / "twin").is_dir() or (SOURCES / sid / "job.json").exists():
                            job = pending.pop(k)
                            taken.add(job)
                            break
                    if job:
                        break
                key = next(keys) if job and job[1] == "codex" else \
                    next(claude_keys) if job and job[1] == "claude" and claude_keys else None
                left = len(pending)
            if job is None:
                if not left and (a.retry_failed or a.retrofit):
                    return  # queue mode keeps waiting: more rows may be queued
                time.sleep(30)  # the next clip is still uploading
                continue
            sid, agent = job
            try:
                if a.retrofit:
                    do_retrofit(retro_rows[sid], agent, key, gpu, port)
                    continue
                if a.retry_failed:
                    redo_failed(f"{sid}__{agent}", agent, key, gpu, port)
                    continue
                data = json.loads((SOURCES / sid / "job.json").read_text())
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
