# SPDX-License-Identifier: Apache-2.0
"""One queue, one editor, one current twin. Run with ``ctl feedback watch``."""

from __future__ import annotations

import fcntl
import json
import os
import shlex
import signal
import subprocess
import time
from pathlib import Path

from .human_refinement_feedback import evidence, result_schema, validate_result


def save(path: Path, value: dict) -> None:
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    temporary.replace(path)


class Page:
    def __init__(self, twin: Path, remote: str = "", remote_twin: str = ""):
        if bool(remote) != bool(remote_twin):
            raise ValueError("--remote and --remote-twin must be supplied together")
        if remote and (remote.startswith("-") or not Path(remote_twin).is_absolute()):
            raise ValueError("use an SSH host and an absolute remote twin directory")
        self.twin, self.remote, self.remote_twin = twin, remote, remote_twin

    def command(self, *args: str) -> list[str]:
        if self.remote:
            return [
                "ssh",
                "-T",
                "-o",
                "BatchMode=yes",
                self.remote,
                f"cd {shlex.quote(self.remote_twin)} && "
                + shlex.join([str(Path(self.remote_twin) / "ctl"), *args, "--json"]),
            ]
        return [str(self.twin / "ctl"), *args, "--json"]

    def call(self, *args: str) -> dict:
        process = subprocess.run(
            self.command(*args), cwd=self.twin, capture_output=True, text=True, timeout=700, check=False
        )
        try:
            reply = json.loads(process.stdout)
        except ValueError as exc:
            raise RuntimeError((process.stderr or process.stdout)[-1500:]) from exc
        if process.returncode or not reply.get("ok"):
            raise RuntimeError(str(reply.get("error", reply)))
        return reply

    def reply(self, serial: int, state: str, text: str) -> dict:
        return self.call("feedback", "reply", str(serial), state, text[:2000])


def prompt(page: Page, item: dict, job: Path) -> str:
    transport = (
        f"The live viewer is on SSH host {page.remote}, twin {page.remote_twin}. "
        f"Edit locally in {page.twin}; sync only this twin to that remote directory BEFORE every render. "
        "Use rsync without --delete, excluding run/ and __pycache__/. Invoke the remote twin ctl over SSH. "
        "Fetch generated images into this twin run/ and open them to inspect. "
        "First compare source files to the served scene; do not overwrite unrelated or unsynced edits."
        if page.remote
        else "The viewer and this twin are local; use ./ctl."
    )
    return f"""Apply this human refinement to the CURRENT live scene. You are the editing worker for one twin.
Working directory: {page.twin}
{transport}
Read repository AGENTS.md, examples/live/AGENTS.md and this twin REPORT.md.
Read the existing reference frames and the latest look sheet before editing.
The request was submitted against scene {item.get("scene_id", "")}; inspect the current build and preserve later edits.
Only edit this twin. Do not edit the library, other twins, NAS scenes, credentials, services, or worker configuration.
Do not spawn other agents. Do not restart the viewer. Do not alter or answer the feedback queue: the worker owns this request.
Do not claim robot rollout success from initial-scene checks. Objects may only be manipulated by finger contact.
Make the requested change, sync before rendering, wait for the build, and inspect the current compare/look sheet and a side snapshot.
Run an initial-scene check with the relevant named objects. Use --note on snapshots so evidence is logged.
Update REPORT.md with the actual change, limitations and evidence. Sync that report too.
Return the requested JSON. For each clause give its exact request_id, an observation, and current_views containing ONLY
basenames of freshly logged look-sheet or snapshot images of the final build. Use blocked for unresolved requests;
never mark done merely because code was written or the generic physics check passed.
The current user refinement, verbatim:
{item["text"]}

{evidence(item["text"])}

Job artifacts are in {job}. Work to completion within this job; do not ask the user through a separate channel.
If human clarification is necessary, return blocked with the precise question in summary.
"""


def run_agent(
    command: list[str], text: str, twin: Path, job: Path, timeout: float, *, schema_override=None, images=None
) -> dict:
    schema, result = job / "schema.json", job / "result.json"
    save(schema, schema_override or result_schema())
    (job / "prompt.txt").write_text(text)
    image_args = [part for image in images or [] for part in ("--image", str(image))]
    argv = [*command, *image_args, "--output-schema", str(schema), "--output-last-message", str(result), "-"]
    with (job / "agent.jsonl").open("w") as log, (job / "agent.stderr").open("w") as errors:
        process = subprocess.Popen(
            argv, cwd=twin, stdin=subprocess.PIPE, stdout=log, stderr=errors, text=True, start_new_session=True
        )
        try:
            process.communicate(text, timeout=timeout)
            if process.returncode:
                raise RuntimeError(f"editing agent exited {process.returncode}; see {job.name}/agent.stderr")
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGTERM)
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(process.pid, signal.SIGKILL)
                    process.wait()
    if not result.is_file():
        raise RuntimeError("editing agent did not return a result")
    return json.loads(result.read_text())


def process_one(page: Page, run_dir: Path, command: list[str], timeout: float, invoke=run_agent) -> bool:
    recover_interrupted(page, run_dir / "worker_status.json")
    items = page.call("feedback", "list")["items"]
    if any(item["state"] == "working" for item in items):
        return False
    item = next((item for item in items if item["state"] == "queued"), None)
    if item is None:
        return False
    readings = page.call("log")["entries"]
    after = max((r["n"] for r in readings), default=0)
    page.call("feedback", "claim", str(item["id"]))
    job = run_dir / f"refinement_{item['id']:04d}_{time.time_ns()}"
    job.mkdir()
    state_path = run_dir / "worker_status.json"
    save(
        state_path,
        {"state": "working", "pid": os.getpid(), "request_id": item["id"], "job": str(job), "started_at": time.time()},
    )
    try:
        result = invoke(command, prompt(page, item, job), page.twin, job, timeout)
        status = page.call("status", "--wait")
        readings = page.call("log")["entries"]
        validate_result(result, item["text"], status, readings, after)
        views = sorted({v for r in result["requirements"] for v in r["current_views"]})
        response = result["summary"] + (" Evidence: " + ", ".join(views) if views else "")
        page.reply(item["id"], result["status"], response)
        save(
            job / "verification.json",
            {"result": result, "scene_id": status.get("scene_id"), "after_reading": after, "checked_at": time.time()},
        )
    except BaseException as exc:
        # Persist before trying the network: restart can finish an interrupted reply.
        save(
            state_path,
            {"state": "interrupted", "pid": os.getpid(), "request_id": item["id"], "job": str(job), "error": str(exc)},
        )
        page.reply(item["id"], "blocked", f"Editing stopped: {type(exc).__name__}: {exc}. Job: {job.name}")
        if isinstance(exc, (KeyboardInterrupt, SystemExit)):
            raise
    save(
        state_path,
        {
            "state": "watching",
            "pid": os.getpid(),
            "last_request_id": item["id"],
            "job": str(job),
            "updated_at": time.time(),
        },
    )
    return True


def recover_interrupted(page: Page, state_path: Path, *, startup: bool = False) -> None:
    if not state_path.exists():
        return
    previous = json.loads(state_path.read_text())
    recoverable = ("working", "interrupted") if startup else ("interrupted",)
    if previous.get("state") not in recoverable:
        return
    serial = previous["request_id"]
    items = page.call("feedback", "list")["items"]
    if any(i["id"] == serial and i["state"] == "working" for i in items):
        page.reply(serial, "blocked", "Previous editing worker was interrupted; inspect its job log before retrying.")
    save(state_path, {**previous, "state": "watching"})


def watch(args) -> int:
    run_dir = Path(args.run_dir).resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    page = Page(run_dir.parent, args.remote, args.remote_twin)
    command = shlex.split(args.agent_command)
    if not command or args.timeout <= 0 or args.interval <= 0:
        raise ValueError("agent command, timeout and interval must be positive/nonempty")
    state_path = run_dir / "worker_status.json"
    with (run_dir / "refinement_worker.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("a refinement worker already owns this twin") from None
        recover_interrupted(page, state_path, startup=True)

        def stop(_signal, _frame):
            raise KeyboardInterrupt

        old_handler = signal.signal(signal.SIGTERM, stop)
        try:
            while True:
                try:
                    process_one(page, run_dir, command, args.timeout)
                    save(state_path, {"state": "watching", "pid": os.getpid(), "updated_at": time.time()})
                except Exception as exc:
                    # Do not overwrite an active-request recovery record when a reply cannot reach the page.
                    print(f"worker: {type(exc).__name__}: {exc}", flush=True)
                    if args.once:
                        return 1
                if args.once:
                    return 0
                time.sleep(args.interval)
        except KeyboardInterrupt:
            return 0
        finally:
            signal.signal(signal.SIGTERM, old_handler)


if __name__ == "__main__":
    from .ctl import main

    raise SystemExit(main())
