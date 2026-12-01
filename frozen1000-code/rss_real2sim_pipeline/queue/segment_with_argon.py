"""Find a short, self-contained sub-task inside long videos that come without annotations, with Gemini (Argon).

Per long video: a small proxy (360p, 1 frame per second, real timestamps kept) is made on the laptop, uploaded to the
Gemini Files API, and gemini-4-argon (thinking MEDIUM) returns 1-3 candidate sub-tasks as JSON. The best candidate is
written in the same shape as segment_openaoe.py's, for cut_segments.py.

The key is read from ~/.codex-rss/gemini.txt (one line, optionally NAME=value) and never printed.

    python segment_with_argon.py --clusters novel_clusters.json --dataset reka --material rigid \
        --nas-root <share> --out segments_reka.json [--scratch DIR] [--limit N]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
MODEL = "gemini-4-argon"

PROMPT = """This is a long first-person recording of someone working ({family}). Dataset notes (Chinese): {desc}

Find 1 to 3 self-contained sub-tasks we could rebuild as a robot simulation scene: one task with a clear start state
and end state, between {lo} and {hi} seconds long, done at one workstation, mostly with rigid objects (no cloth,
liquids, food or powders), with the hands and objects clearly visible, and without the camera wearer walking away.
Prefer a sub-task where objects change state in a way that can be checked (inserted, opened, assembled, sorted,
stacked, fastened, cut). Times are seconds from the start of the video, as shown by the video's own timestamps.

Return JSON only:
{{"segments": [{{"t0": <s>, "t1": <s>, "task": "<one imperative sentence>",
  "objects": ["<object>", ...], "actions": ["<s from t0> <what happens>", ...],
  "start_state": "<...>", "end_state": "<...>", "visibility": "good|partial|poor", "rigid_only": true|false}}]}}"""


def api_key() -> str:
    line = (Path.home() / ".codex-rss" / "gemini.txt").read_text().strip().splitlines()[0].strip().strip("\"'")
    return re.sub(r"^(export\s+)?[A-Za-z_][A-Za-z0-9_]*\s*=\s*", "", line).strip().strip("\"'")


def proxy(src: Path, out: Path) -> None:
    subprocess.run([FFMPEG, "-v", "error", "-y", "-i", str(src), "-an", "-vf", "scale=-2:360,fps=1",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "32", "-pix_fmt", "yuv420p", str(out)],
                   check=True)


def ask(client, types, video: Path, prompt: str) -> dict:
    f = client.files.upload(file=str(video))
    while f.state.name == "PROCESSING":
        time.sleep(5)
        f = client.files.get(name=f.name)
    if f.state.name != "ACTIVE":
        raise RuntimeError(f"upload state {f.state.name}")
    try:
        cfg = types.GenerateContentConfig(response_mime_type="application/json",
                                          thinking_config=types.ThinkingConfig(thinking_level="medium"))
        r = client.models.generate_content(model=MODEL, contents=[f, prompt], config=cfg)
        return json.loads(r.text)
    finally:
        try:
            client.files.delete(name=f.name)
        except Exception:  # noqa: BLE001
            pass


def pick(segs: list[dict], lo: float, hi: float) -> dict | None:
    def good(s):
        d = float(s["t1"]) - float(s["t0"])
        return lo * 0.8 <= d <= hi * 1.2 and s.get("rigid_only", True) and s.get("visibility") != "poor"
    ok = [s for s in segs if good(s)]
    ok.sort(key=lambda s: (s.get("visibility") == "good", len(s.get("actions") or [])), reverse=True)
    return ok[0] if ok else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clusters", required=True)
    ap.add_argument("--dataset", default="reka")
    ap.add_argument("--material", default="rigid")
    ap.add_argument("--nas-root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--scratch", default="/tmp")
    ap.add_argument("--min", type=float, default=20)
    ap.add_argument("--max", type=float, default=90)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args(argv)
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key())
    clusters = [c for c in json.loads(Path(a.clusters).read_text())
                if c["dataset"] == a.dataset and (not a.material or c["material"] == a.material)]
    if a.limit:
        clusters = clusters[: a.limit]
    out_path = Path(a.out)
    found = json.loads(out_path.read_text()) if out_path.exists() else []
    done = {s["task_cluster_key"] for s in found}
    all_clusters = json.loads(Path(a.clusters).read_text())
    for c in clusters:
        key = f"{a.dataset}-{all_clusters.index(c):03d}"
        if key in done:
            continue
        clip_id, dur, rel = c["clips"][0]
        src = Path(a.nas_root) / rel
        work = Path(tempfile.mkdtemp(prefix="argon.", dir=a.scratch))
        t = time.time()
        try:
            proxy(src, work / "proxy.mp4")
            reply = ask(client, types, work / "proxy.mp4",
                        PROMPT.format(family=c["family"], desc=c["desc"], lo=int(a.min), hi=int(a.max)))
            best = pick(reply.get("segments") or [], a.min, a.max)
            if best:
                found.append({"clip_id": clip_id, "rel": rel, "family": c["family"], "material": c["material"],
                              "task_cluster": all_clusters.index(c), "task_cluster_key": key,
                              "t0": float(best["t0"]), "t1": float(best["t1"]), "objects": best.get("objects", []),
                              "actions": best.get("actions", []), "task": best.get("task", ""),
                              "start_state": best.get("start_state", ""), "end_state": best.get("end_state", ""),
                              "clip_description_zh": c["desc"], "selected_by": f"{MODEL} on a 360p 1 fps proxy"})
                out_path.write_text(json.dumps(found, indent=1, ensure_ascii=False))
            msg = (f"{best['t1'] - best['t0']:.0f}s at {best['t0']:.0f}s: {best.get('task', '')[:70]}" if best
                   else f"no usable segment ({len(reply.get('segments') or [])} candidates)")
        except Exception as exc:  # noqa: BLE001
            msg = f"error {type(exc).__name__}: {str(exc)[:150]}"
        finally:
            for p in work.glob("*"):
                p.unlink()
            work.rmdir()
        print(f"{c['family']:28s} {dur:5.0f}s video, {time.time() - t:4.0f}s -> {msg}", flush=True)
    print(f"segments: {len(found)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
