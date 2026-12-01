"""Find a short, self-contained sub-task inside long Open-AoE clips, from their action annotations.

Each Open-AoE clip folder has ``ego_annotation/ego_action_annotation.json``: every few seconds a verb, an object
and an English sentence. This splits the clip into episodes where the person keeps working on the same things,
and keeps the best episode of ``--min``..``--max`` seconds: the most distinct manipulation verbs.

    python segment_openaoe.py --clusters novel_clusters.json --nas-root <share> --out segments.json [--per-task 1]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

MANIP = {"grasp", "pick", "pick up", "take", "place", "put", "insert", "remove", "open", "close", "screw", "unscrew",
         "tighten", "loosen", "attach", "detach", "connect", "disconnect", "press", "push", "pull", "lift", "align",
         "fold", "unfold", "peel", "cut", "pour", "scoop", "stack", "assemble", "disassemble", "plug", "unplug",
         "rotate", "turn", "twist", "slide", "flip", "hold", "seal", "tape", "wrap", "fasten", "hammer", "drill",
         "sand", "wipe", "stick", "label", "sort", "fill", "stir", "spread", "adjust", "mount", "install"}
IDLE = {"look", "observe", "inspect", "check", "wait", "idle", "walk", "reach", "move hand", "examine"}


def load(path: Path) -> list[dict]:
    out = []
    for e in json.loads(path.read_text()):
        t0, t1 = float(e["start_ts"]), float(e["end_ts"])
        acts = e.get("atomic_action") or []
        out.append({"t0": t0, "t1": t1,
                    "verbs": {str(a.get("verb", "")).lower().strip() for a in acts},
                    "objects": {str(a.get("object", "")).lower().strip() for a in acts if a.get("object")},
                    "text": " ".join(str(a.get("description", "")) for a in acts)})
    return sorted(out, key=lambda e: e["t0"])


def episodes(entries: list[dict], lo: float, hi: float) -> list[list[dict]]:
    eps, cur = [], []
    for e in entries:
        if cur:
            recent = set().union(*(x["objects"] for x in cur[-3:]))
            span = e["t1"] - cur[0]["t0"]
            new_subject = e["objects"] and recent and not (e["objects"] & recent)
            gap = e["t0"] - cur[-1]["t1"] > 5
            if span > hi or gap or (new_subject and cur[-1]["t1"] - cur[0]["t0"] >= lo):
                eps.append(cur)
                cur = []
        cur.append(e)
    if cur:
        eps.append(cur)
    return eps


def score(ep: list[dict], lo: float, hi: float) -> float:
    dur = ep[-1]["t1"] - ep[0]["t0"]
    if dur < lo or dur > hi:
        return -1
    verbs = set().union(*(e["verbs"] for e in ep))
    manip = {v for v in verbs if v in MANIP or any(v.startswith(m) for m in MANIP)}
    idle = sum(1 for e in ep if e["verbs"] and e["verbs"] <= IDLE) / len(ep)
    return len(manip) + 0.5 * len(set().union(*(e["objects"] for e in ep))) ** 0.5 - 3 * idle


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clusters", required=True)
    ap.add_argument("--nas-root", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--min", type=float, default=20)
    ap.add_argument("--max", type=float, default=90)
    ap.add_argument("--per-task", type=int, default=1, help="clips tried per novel task, best segment kept")
    ap.add_argument("--material", default="", help="rigid | deform | '' for both")
    a = ap.parse_args(argv)
    clusters = [c for c in json.loads(Path(a.clusters).read_text()) if c["dataset"] == "openaoe"
                and (not a.material or c["material"] == a.material)]
    found, missing = [], 0
    for ci, c in enumerate(clusters):
        best = None
        for clip_id, dur, rel in c["clips"][: max(1, a.per_task)]:
            ann = Path(a.nas_root) / rel / "ego_annotation" / "ego_action_annotation.json"
            if not ann.exists():
                missing += 1
                continue
            for ep in episodes(load(ann), a.min, a.max):
                s = score(ep, a.min, a.max)
                if s > 0 and (best is None or s > best["score"]):
                    best = {"clip_id": clip_id, "rel": rel, "family": c["family"], "material": c["material"],
                            "task_cluster": ci, "t0": ep[0]["t0"], "t1": ep[-1]["t1"], "score": round(s, 2),
                            "objects": sorted(set().union(*(e["objects"] for e in ep)))[:12],
                            "actions": [f"{e['t0'] - ep[0]['t0']:.0f}s {e['text']}" for e in ep],
                            "clip_description_zh": c["desc"]}
        if best:
            found.append(best)
        print(f"[{ci + 1}/{len(clusters)}] {c['family']:28s} "
              + (f"{best['t1'] - best['t0']:4.0f}s score {best['score']:4.1f}" if best else "no segment"), flush=True)
    Path(a.out).write_text(json.dumps(found, indent=1, ensure_ascii=False))
    print(f"segments: {len(found)} of {len(clusters)} tasks; clips without annotation: {missing}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
