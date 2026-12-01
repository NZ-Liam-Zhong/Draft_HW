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


def _host_of_stamp(d: Path) -> str:
    """Which host delivered the NAS copy (written beside the stamp from 2026-11-06; unknown before)."""
    try:
        return (d / "status.host").read_text().strip()
    except OSError:
        return ""


def dest_for(nas_out: Path, name: str) -> Path:
    scene_id, _, agent = name.rpartition("__")
    return nas_out / scene_id if agent == "codex" else nas_out / scene_id / f"_{agent}"


def pull(host: str, name: str, dest: Path, scratch: Path) -> dict:
    stage = Path(tempfile.mkdtemp(prefix=f"{name}.", dir=scratch))
    try:
        rs = ["rsync", "-az", "--no-perms", "--chmod=ugo=rwX"]  # -z: the AutoDL link is ~40 KB/s per connection; logs and .usda compress ~10x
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
    # 2026-11-09 (user-approved): a build the content filter stopped, or one that built nothing (verdict empty_scene),
    # is never copied: with only the robot in it, it "passes" Isaac (18 such builds had reached the NAS as scenes).
    if todo:
        probe = ("python3 -c \"import json,glob,os\n"
                 f"for f in glob.glob(os.path.expanduser('~/{REMOTE}/results/*/status.json')):\n"
                 " try:\n  s=json.load(open(f))\n except Exception:\n  continue\n"
                 " v=s.get('verdict') or {}\n"
                 " if s.get('failure_category')=='content_blocked' or (isinstance(v,dict) and v.get('empty_scene')):\n"
                 "  print(f.split('/')[-2])\"")
        r = subprocess.run(["ssh", "-o", "BatchMode=yes", a.host, probe], capture_output=True, text=True)
        empty = set(r.stdout.split()) if r.returncode == 0 else None
        if empty is None:  # cannot tell: copy nothing new this round rather than risk an empty build
            print(f"{time.strftime('%H:%M:%S')} could not check {a.host} for empty builds; skipping this round", flush=True)
            return 0
        skipped_empty = [n for n, _ in todo if n in empty]
        if skipped_empty:
            todo = [(n, t) for n, t in todo if n not in empty]
            ef = Path(a.scratch) / "empty_skipped.txt"
            seen = set(ef.read_text().split()) if ef.exists() else set()
            new = [n for n in skipped_empty if n not in seen]
            if new:
                print(f"{time.strftime('%H:%M:%S')} not copied (content-blocked or empty build): {', '.join(new)}", flush=True)
                ef.write_text("\n".join(sorted(seen | set(new))) + "\n")
    if a.replace_only_if_pass:
        # 2026-11-06 (user-approved): a rebuild may replace a scene already on the NAS only if the new one passes
        # Isaac; the old one is kept inside it as _pre_rebuild/ (folders starting "_" survive the copy).
        skipf = Path(a.scratch) / "replace_skipped.json"
        try:
            skipped = json.loads(skipf.read_text())
        except (OSError, ValueError):
            skipped = {}
        # 2026-11-07 (user: no incorrect information on the NAS): an eval rebuild (--eval-ids) is copied only when it
        # passes Isaac, even when nothing is on the NAS yet (a content-filter-blocked or empty build is not a scene).
        eval_ids = set()
        if a.eval_ids:
            try:
                eval_ids = {l.strip() for l in open(a.eval_ids) if l.strip()}
            except OSError:
                pass
        keep = []
        for n, t in todo:
            d = dest_for(nas_out, n)
            # 2026-11-07: a same-host re-run is gated too (a failed rebuild that built nothing had replaced a
            # scene, and its stale isaac/ read as a pass); only a scene not on the NAS yet is copied unconditionally.
            if not (d / "status.json").exists() and n.rpartition("__")[0] not in eval_ids:
                keep.append((n, t)); continue
            if skipped.get(n) == t:
                continue
            ok = subprocess.run(["ssh", "-o", "BatchMode=yes", a.host, "python3 -c \"import json,sys; "
                                 f"import os; s=json.load(open(os.path.expanduser('~/{REMOTE}/results/{n}/status.json'))); "
                                 "print((s.get('isaac') or {}).get('isaac_check_ok'))\""],
                                capture_output=True, text=True).stdout.strip().splitlines()[-1:] == ["True"]
            if not ok:
                skipped[n] = t
                print(f"{time.strftime('%H:%M:%S')} kept the NAS scene {d.name}: the rebuild on {a.host} does not pass", flush=True)
                continue
            if not (d / "status.json").exists():  # a passing eval rebuild that is new on the NAS
                keep.append((n, t)); continue
            pre = d / "_pre_rebuild"
            if pre.exists():  # keep every earlier version: _pre_rebuild, _pre_rebuild.2, ...
                k = 2
                while (d / f"_pre_rebuild.{k}").exists():
                    k += 1
                pre = d / f"_pre_rebuild.{k}"
            if not pre.exists():
                pre.mkdir()
                for sub in ("twin", "isaac", "status.json", "logs"):
                    if (d / sub).exists():
                        shutil.move(str(d / sub), str(pre / sub))
            print(f"{time.strftime('%H:%M:%S')} replacing {d.name} with the passing rebuild from {a.host}", flush=True)
            keep.append((n, t))
        todo = keep
        skipf.write_text(json.dumps(skipped))
    pulled = []

    def one(item):  # the link is throttled per connection, so a few scenes are pulled at once (2026-11-06)
        n, t = item
        res = pull(a.host, n, dest_for(nas_out, n), Path(a.scratch))
        if res["status"] == "ok":
            (dest_for(nas_out, n) / stamp_name).write_text(str(t))
            (dest_for(nas_out, n) / "status.host").write_text(a.host)
        print(f"{time.strftime('%H:%M:%S')} {json.dumps(res)}", flush=True)
        return n

    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=3) as ex:
        pulled = list(ex.map(one, todo))
    return len(pulled)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="scene-creation")
    ap.add_argument("--nas-out", required=True)
    ap.add_argument("--scratch", default="/tmp")
    ap.add_argument("--watch", type=float, default=0)
    ap.add_argument("--replace-only-if-pass", action="store_true",
                    help="a scene already on the NAS from another host is replaced only by a passing result")
    ap.add_argument("--eval-ids", default="", help="file of eval rebuild scene ids: copied only when they pass Isaac")
    a = ap.parse_args(argv)
    once(a)
    while a.watch:
        time.sleep(a.watch)
        once(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
