"""Convert Record3D ``.r3d`` captures (CaryX) into what the real2sim agent reads.

Per clip, into ``<out_root>/<clip>/``:

* ``rgb.mp4``     H.264, every ``--stride``-th frame (60 fps source -> 30 fps), full resolution.
* ``depth.npz``   ``depth`` float16 metres (N, 192, 256), ``conf`` uint8 0/1/2 (ARKit confidence),
                  ``frame_index`` (source frame of each row), ``t`` seconds -- the same frames as the video.
* ``camera.json`` RGB and depth intrinsics (row-major 3x3), per-frame camera poses as Record3D
                  writes them (``qx qy qz qw tx ty tz``, camera-to-world, ARKit: +y up, camera looks
                  down -z), ``initPose``, timestamps, fps.
* ``source_info.json`` NAS path, manifest row, sizes, sha256 of the .r3d -- written last: its presence
                  means the folder is complete.

The .r3d is copied off the NAS to local scratch first (one sequential read), converted there, and the
result is copied up under ``<clip>.partial`` and renamed, so a crash never leaves a half folder that
looks finished.

    python convert_r3d.py --manifest <manifest.csv> --nas-root <share root> --out-root <dir> [--workers 3]
"""

from __future__ import annotations

import argparse
import concurrent.futures as cf
import csv
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import time
import traceback
import zipfile
from pathlib import Path

import imageio.v2 as imageio
import liblzfse
import numpy as np
from PIL import Image


def clip_name(clip_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_.-]", "_", clip_id.replace(":", "__"))


def _k_rowmajor(k_colmajor) -> list[list[float]]:
    return np.asarray(k_colmajor, float).reshape(3, 3).T.tolist()


def convert_one(r3d: Path, out_dir: Path, *, stride: int = 2, crf: int = 20) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    z = zipfile.ZipFile(r3d)
    meta = json.loads(z.read("metadata"))
    names = set(z.namelist())
    n = len(meta["frameTimestamps"])
    fps_src = float(meta.get("fps", 60))
    keep = list(range(0, n, stride))
    fps_out = fps_src / stride

    writer = imageio.get_writer(
        str(out_dir / "rgb.mp4"), fps=fps_out, codec="libx264", quality=None,
        ffmpeg_params=["-crf", str(crf), "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart"],
        macro_block_size=8,
    )
    dh, dw = int(meta["dh"]), int(meta["dw"])
    depth = np.zeros((len(keep), dh, dw), np.float16)
    conf = np.zeros((len(keep), dh, dw), np.uint8)
    missing = 0
    try:
        for row, i in enumerate(keep):
            img = Image.open(io.BytesIO(z.read(f"rgbd/{i}.jpg"))).convert("RGB")
            writer.append_data(np.asarray(img))
            if f"rgbd/{i}.depth" in names:
                d = np.frombuffer(liblzfse.decompress(z.read(f"rgbd/{i}.depth")), np.float32).reshape(dh, dw)
                depth[row] = d.astype(np.float16)
            else:
                missing += 1
            if f"rgbd/{i}.conf" in names:
                conf[row] = np.frombuffer(liblzfse.decompress(z.read(f"rgbd/{i}.conf")), np.uint8).reshape(dh, dw)
    finally:
        writer.close()
    ts = np.asarray(meta["frameTimestamps"], float)
    np.savez_compressed(out_dir / "depth.npz", depth=depth, conf=conf, frame_index=np.asarray(keep, np.int32),
                        t=(ts[keep] - ts[0]).astype(np.float32))
    k = _k_rowmajor(meta["K"])
    sx, sy = dw / float(meta["w"]), dh / float(meta["h"])
    k_depth = [[k[0][0] * sx, 0.0, k[0][2] * sx], [0.0, k[1][1] * sy, k[1][2] * sy], [0.0, 0.0, 1.0]]
    poses = meta.get("poses") or []
    camera = {
        "source_format": "Record3D r3d",
        "rgb_size": [int(meta["w"]), int(meta["h"])],
        "depth_size": [dw, dh],
        "fps_source": fps_src,
        "fps_video": fps_out,
        "stride": stride,
        "frames_source": n,
        "frames_video": len(keep),
        "duration_s": float(ts[-1] - ts[0]) if n else 0.0,
        "K_rgb": k,
        "K_depth": k_depth,
        "pose_convention": "per frame [qx, qy, qz, qw, tx, ty, tz], camera-to-world, ARKit (+y up, camera looks down -z)",
        "init_pose": meta.get("initPose"),
        "poses": [poses[i] for i in keep] if len(poses) == n else poses,
        "t": (ts[keep] - ts[0]).round(6).tolist(),
        "depth_units": "metres (float16); 0 = no reading; conf 0 low / 1 medium / 2 high",
        "frames_missing_depth": missing,
        "camera_type": meta.get("cameraType"),
    }
    (out_dir / "camera.json").write_text(json.dumps(camera))
    return camera


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def process(row: dict, nas_root: Path, out_root: Path, scratch: Path, stride: int) -> dict:
    name = clip_name(row["clip_id"])
    final = out_root / name
    if (final / "source_info.json").exists():
        return {"clip": name, "status": "skipped (done)"}
    rel = row["ready_path"].split("/Data/", 1)[-1]
    src = nas_root / rel
    started = time.time()
    work = Path(tempfile.mkdtemp(prefix=f"{name}.", dir=scratch))
    try:
        local = work / src.name
        shutil.copyfile(src, local)
        sha = _sha256(local)
        out = work / name
        cam = convert_one(local, out, stride=stride)
        info = {
            "schema": "rss-source/1",
            "clip_id": row["clip_id"],
            "nas_relative_path": rel,
            "dataset": row["dataset"],
            "tier": row["tier"],
            "task_family": row["family_dir"],
            "work_description": row["work_description"],
            "manifest_duration_s": float(row["duration_s"] or 0),
            "r3d_sha256": sha,
            "r3d_bytes": local.stat().st_size,
            "frames_video": cam["frames_video"],
            "license_note": row["license_note"],
            "converted_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "converter": "rss_real2sim_pipeline/r3d/convert_r3d.py",
        }
        info_text = json.dumps(info, indent=2, ensure_ascii=False)
        partial = out_root / f"{name}.partial"
        if partial.exists():
            shutil.rmtree(partial)
        partial.mkdir(parents=True)
        for f in ("rgb.mp4", "depth.npz", "camera.json"):
            shutil.copyfile(out / f, partial / f)
        (partial / "source_info.json").write_text(info_text)
        if final.exists():
            shutil.rmtree(final)
        partial.rename(final)
        sizes = {f: (final / f).stat().st_size for f in ("rgb.mp4", "depth.npz")}
        return {"clip": name, "status": "ok", "seconds": round(time.time() - started, 1), "sizes": sizes,
                "frames": cam["frames_video"]}
    except Exception as exc:  # noqa: BLE001 - one bad capture must not stop the batch
        return {"clip": name, "status": "error", "error": f"{type(exc).__name__}: {exc}",
                "trace": traceback.format_exc()[-1500:]}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--nas-root", required=True, help="share root that /Data/ in ready_path maps to")
    ap.add_argument("--out-root", required=True)
    ap.add_argument("--scratch", default=os.environ.get("TMPDIR", "/tmp"))
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--stride", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--ledger", default="")
    ap.add_argument("--only", default="", help="file of clip_ids to convert (one per line); default all caryx")
    a = ap.parse_args(argv)
    rows = [r for r in csv.DictReader(open(a.manifest, encoding="utf-8")) if r["dataset"] == "caryx"]
    if a.only:
        wanted = {line.strip() for line in open(a.only) if line.strip()}
        rows = [r for r in rows if r["clip_id"] in wanted]
    rows.sort(key=lambda r: (r["tier"], r["clip_id"]))  # A_yes first
    if a.limit:
        rows = rows[: a.limit]
    out_root = Path(a.out_root)
    out_root.mkdir(parents=True, exist_ok=True)
    ledger = Path(a.ledger) if a.ledger else out_root / "_convert_ledger.jsonl"
    ok = err = 0
    with cf.ThreadPoolExecutor(a.workers) as pool:
        futs = [pool.submit(process, r, Path(a.nas_root), out_root, Path(a.scratch), a.stride) for r in rows]
        for i, fut in enumerate(cf.as_completed(futs), 1):
            res = fut.result()
            ok += res["status"] == "ok"
            err += res["status"] == "error"
            with open(ledger, "a") as f:
                f.write(json.dumps(res) + "\n")
            print(f"[{i}/{len(rows)}] {res['clip']}: {res['status']} {res.get('seconds', '')} {res.get('error', '')}",
                  flush=True)
    print(f"done: ok={ok} error={err} total={len(rows)}")
    return 0 if err == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
