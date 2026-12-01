"""Laptop side: bring finished scenes from the scene host to the NAS, ``Finished_Scenes/rss/<scene_id>/``.

A scene is finished on the host when ``~/rss/results/<scene_id>__<agent>/status.json`` exists. Per scene on the NAS:

    <scene_id>/                 (Codex, the batch agent)   or   <scene_id>/_<agent>/ for any other agent
      twin/        the twin folder: scene.py, helpers, assets/, ref/ (stills, camera.json; not the clip),
                   REPORT.md, task.json, job.json, run/ (comparison and look-sheet pictures, check readings)
      isaac/       scene.usda + textures/ + manifest.json + validation / roundtrip / isaac_check .json
      logs/        the agent's prompt, last message and event log; the export and gate logs
      status.json  copied last: its presence on the NAS means the scene folder is complete

Already-copied scenes are skipped. Runs once, or with ``--watch S`` every S seconds until stopped.

    python pull_results.py --host scene-creation --nas-out <share>/Finished_Scenes/rss [--watch 300]
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REMOTE = "rss"
TWINS = f"{REMOTE}/robosimstudio/examples/live/twins"


def copy_plain(src: Path, dst: Path) -> None:
    """Contents only: the NAS's gvfs mount refuses the timestamp/permission copy that shutil.copytree does."""
    for d in [src, *[p for p in src.rglob("*") if p.is_dir()]]:
        (dst / d.relative_to(src)).mkdir(parents=True, exist_ok=True)
    for f in src.rglob("*"):
        if f.is_file() and f.name != "status.json.next":
            shutil.copyfile(f, dst / f.relative_to(src))


def finished_on_host(host: str) -> dict[str, int]:
    """name -> mtime of its status.json on the host (a re-export rewrites it, so the NAS copy is refreshed)."""
    out = subprocess.run(["ssh", "-o", "BatchMode=yes", host,
                          f"cd ~/{REMOTE}/results 2>/dev/null && stat -c '%Y %n' */status.json"],
                         capture_output=True, text=True).stdout
    found = {}
    for line in out.splitlines():
        t, _, path = line.partition(" ")
        if t.isdigit():
            found[path.split("/")[0]] = int(t)
    return found


def dest_for(nas_out: Path, name: str) -> Path:
    scene_id, _, agent = name.rpartition("__")
    return nas_out / scene_id if agent == "codex" else nas_out / scene_id / f"_{agent}"


def pull(host: str, name: str, dest: Path, scratch: Path) -> dict:
    stage = Path(tempfile.mkdtemp(prefix=f"{name}.", dir=scratch))
    try:
        rs = ["rsync", "-a", "--no-perms", "--chmod=ugo=rwX"]
        subprocess.run([*rs, "--exclude", "ref/clip.mp4", "--exclude", "*.sock", "--exclude", "*.pid",
                        "--exclude", "__pycache__", "--exclude", "run/*.mp4",
                        f"{host}:{TWINS}/{name}/", str(stage / "twin")], check=True)
        subprocess.run([*rs, "--exclude", "status.json", f"{host}:{REMOTE}/results/{name}/", str(stage)], check=True)
        subprocess.run([*rs, f"{host}:{REMOTE}/runner/logs/{name}/", str(stage / "logs")], check=True)
        subprocess.run([*rs, f"{host}:{REMOTE}/results/{name}/status.json", str(stage / "status.json.next")],
                       check=True)
        mb = sum(p.stat().st_size for p in stage.rglob("*") if p.is_file()) / 1e6
        # The NAS (gvfs) is slow per file: copy the tree, then the status file last, then nothing else.
        part = dest.with_name(dest.name + ".partial")
        if part.exists():
            shutil.rmtree(part)
        copy_plain(stage, part)
        shutil.copyfile(stage / "status.json.next", part / "status.json")
        if dest.exists():
            keep = [p for p in dest.iterdir() if p.name.startswith("_")]  # other agents' folders inside it
            for p in keep:
                shutil.move(str(p), part / p.name)
            shutil.rmtree(dest)
        part.rename(dest)
        return {"name": name, "status": "ok", "mb": round(mb, 1), "dest": str(dest)}
    except Exception as exc:  # noqa: BLE001
        return {"name": name, "status": "error", "error": f"{type(exc).__name__}: {exc}"}
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def once(a) -> int:
    nas_out = Path(a.nas_out)
    stamp_name = "status.host_mtime"
    todo = []
    for n, t in sorted(finished_on_host(a.host).items()):
        d = dest_for(nas_out, n)
        stamp = d / stamp_name
        if not (d / "status.json").exists():
            todo.append((n, t))
        elif not stamp.exists() or int(stamp.read_text().strip() or 0) < t:
            todo.append((n, t))  # re-exported on the host since it was copied
    pulled = []
    for n, t in todo:
        res = pull(a.host, n, dest_for(nas_out, n), Path(a.scratch))
        if res["status"] == "ok":
            (dest_for(nas_out, n) / stamp_name).write_text(str(t))
        print(f"{time.strftime('%H:%M:%S')} {json.dumps(res)}", flush=True)
        pulled.append(n)
    return len(pulled)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="scene-creation")
    ap.add_argument("--nas-out", required=True)
    ap.add_argument("--scratch", default="/tmp")
    ap.add_argument("--watch", type=float, default=0)
    a = ap.parse_args(argv)
    once(a)
    while a.watch:
        time.sleep(a.watch)
        once(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
