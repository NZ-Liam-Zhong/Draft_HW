"""Shrink a queued clip into what the agent needs on the GPU host, small enough for the slow uplink.

Per clip, into ``<out>/<scene_id>/``:

* ``clip.mp4``   proxy: ``--width`` px wide (960), ``--fps`` (10), H.264 CRF ``--crf`` (28), no audio.
                 The agent pulls stills from it with ``./ctl ref frames clip.mp4 --at ...``.
* ``first.jpg``, ``last.jpg``  full-resolution first and last frames, for close comparison.
* ``proxy.json`` source path, original size/fps/duration, proxy settings and sizes.

    python make_proxy.py --queue queue.csv --nas-root <share> --out <dir> [--limit N] [--only id,...]
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import json
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def probe(src: Path) -> dict:
    out = subprocess.run([FFMPEG, "-hide_banner", "-i", str(src)], capture_output=True, text=True).stderr
    import re

    m = re.search(r"Video: .*?, (\d{2,5})x(\d{2,5})", out)
    f = re.search(r"([\d.]+) fps", out)
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", out)
    return {
        "width": int(m.group(1)) if m else None,
        "height": int(m.group(2)) if m else None,
        "fps": float(f.group(1)) if f else None,
        "duration_s": (int(d.group(1)) * 3600 + int(d.group(2)) * 60 + float(d.group(3))) if d else None,
    }


def make(row: dict, nas_root: Path, out_root: Path, width: int, fps: int, crf: int) -> dict:
    src = nas_root / row["source"]
    out = out_root / row["scene_id"]
    if (out / "proxy.json").exists():
        return {"scene_id": row["scene_id"], "status": "skipped (done)"}
    out.mkdir(parents=True, exist_ok=True)
    try:
        info = probe(src)
        vf = f"scale='min({width},iw)':-2,fps={fps}"
        subprocess.run([FFMPEG, "-v", "error", "-y", "-i", str(src), "-an", "-vf", vf, "-c:v", "libx264",
                        "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                        str(out / "clip.mp4")], check=True)
        subprocess.run([FFMPEG, "-v", "error", "-y", "-i", str(src), "-frames:v", "1", "-q:v", "3",
                        str(out / "first.jpg")], check=True)
        subprocess.run([FFMPEG, "-v", "error", "-y", "-sseof", "-0.5", "-i", str(src), "-update", "1", "-q:v", "3",
                        str(out / "last.jpg")], check=True)
        sizes = {f.name: f.stat().st_size for f in out.iterdir()}
        meta = {"scene_id": row["scene_id"], "clip_id": row["clip_id"], "dataset": row["dataset"],
                "source": row["source"], "original": info,
                "proxy": {"width": width, "fps": fps, "crf": crf}, "bytes": sizes}
        (out / "proxy.json").write_text(json.dumps(meta, indent=2))
        return {"scene_id": row["scene_id"], "status": "ok", "bytes": sum(sizes.values())}
    except Exception as exc:  # noqa: BLE001
        return {"scene_id": row["scene_id"], "status": "error", "error": f"{type(exc).__name__}: {exc}"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", required=True)
    ap.add_argument("--nas-root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--width", type=int, default=960)
    ap.add_argument("--fps", type=int, default=10)
    ap.add_argument("--crf", type=int, default=28)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    rows = list(csv.DictReader(open(a.queue)))
    if a.only:
        want = set(a.only.split(","))
        rows = [r for r in rows if r["scene_id"] in want]
    if a.limit:
        rows = rows[: a.limit]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with cf.ThreadPoolExecutor(a.workers) as pool:
        for res in pool.map(lambda r: make(r, Path(a.nas_root), out, a.width, a.fps, a.crf), rows):
            print(json.dumps(res), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
