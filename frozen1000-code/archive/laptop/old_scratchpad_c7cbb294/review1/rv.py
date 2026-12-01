#!/usr/bin/env python3
"""Helpers for review_loop.sh (laptop side).

  rv.py scan <max>                 -> print "<scene_id>\t<delivery_mtime>" of scenes due for review
  rv.py finalize <job_dir> <scene_dir|-> [--dry]
                                   -> parse E's out.json, write verdict.json in job_dir; unless --dry:
                                      NAS VISUAL_REVIEW.json (+ NEEDS_REVIEW.md if flag and absent), queue line,
                                      state + digest. Prints "<verdict>\t<cost>\t<top issue>".
NAS writes are limited to <scene>/VISUAL_REVIEW.json and <scene>/NEEDS_REVIEW.md (only if absent).
"""
import json, os, re, sys, time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
NAS = Path("/mnt/nas/Finished_Scenes/rss")
STATE = HERE / "state.tsv"          # scene \t delivery_mtime \t verdict \t utc   (one line per finished review)
TRIES = HERE / "tries.tsv"          # scene \t delivery_mtime   (one line per failed attempt)
START = HERE / "start_marker"
DIGEST = HERE / "review_digest.txt"
QUEUE = HERE.parent / "aux1" / "queue_in.txt"
MIN_AGE = 180                       # seconds a delivery must be quiet before review
MAX_REVIEWS = 3                     # per scene (re-deliveries re-reviewed up to this many times)
MAX_TRIES = 3                       # failed attempts per delivery before giving up


def utc():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def delivery_mtime(d: Path) -> float:
    m = 0.0
    for f in (d / "status.json", d / "twin" / "scene.py"):
        try:
            m = max(m, f.stat().st_mtime)
        except OSError:
            pass
    return m


def read_tsv(p: Path):
    if not p.exists():
        return []
    return [l.rstrip("\n").split("\t") for l in p.read_text().splitlines() if l.strip()]


def scan(maxn: int):
    start = float(START.read_text().strip())
    done, nrev = {}, {}
    for r in read_tsv(STATE):
        done[r[0]] = max(done.get(r[0], 0.0), float(r[1]))
        nrev[r[0]] = nrev.get(r[0], 0) + 1
    fails = {}
    for r in read_tsv(TRIES):
        fails[(r[0], r[1])] = fails.get((r[0], r[1]), 0) + 1
    now, due = time.time(), []
    for e in os.scandir(NAS):
        n = e.name
        if n.startswith("_") or not e.is_dir():
            continue
        d = Path(e.path)
        if not (d / "twin").is_dir():
            continue
        m = delivery_mtime(d)
        if m <= start or now - m < MIN_AGE:
            continue
        if m <= done.get(n, 0.0) or nrev.get(n, 0) >= MAX_REVIEWS:
            continue
        if fails.get((n, f"{m:.0f}"), 0) >= MAX_TRIES:
            continue
        due.append((m, n))
    for m, n in sorted(due)[:maxn]:
        print(f"{n}\t{m:.0f}")


def parse_out(job: Path):
    """-> (verdict dict or None, cost, error string)."""
    info = json.loads((job / "job.json").read_text())
    if info.get("mode") == "skip":
        return {"verdict": "skipped", "issues": [], "summary": "skipped: no render (no cmp_*_beside.png, "
                "no ref frame + snap_*.png pair)"}, 0.0, None
    try:
        d = json.loads((job / "out.json").read_text())
    except Exception as exc:
        err = (job / "err.txt").read_text()[-300:] if (job / "err.txt").exists() else ""
        return None, None, f"no/invalid out.json ({type(exc).__name__}) {err!r}"
    cost = d.get("total_cost_usd")
    if d.get("is_error"):
        return None, cost, f"cli error: {str(d.get('result') or d.get('subtype'))[:300]}"
    res = d.get("result") or ""
    m = re.search(r"\{.*\}", res, re.S)
    try:
        v = json.loads(m.group(0))
    except Exception:
        return None, cost, f"unparseable result: {res[:300]!r}"
    issues = [i for i in v.get("issues") or [] if isinstance(i, dict)]
    for i in issues:
        i["severity"] = "major" if str(i.get("severity", "")).lower() == "major" else "minor"
    major = [i for i in issues if i["severity"] == "major"]
    out = {"verdict": "flag" if major else "ok", "issues": issues, "summary": v.get("summary", "")}
    if v.get("verdict") not in ("ok", "flag") or (v.get("verdict") == "flag") != bool(major):
        out["note"] = f"model said verdict={v.get('verdict')!r}; normalised by the major-issue rule"
    return out, cost, None


def top_issue(v):
    iss = v.get("issues") or []
    iss = sorted(iss, key=lambda i: i.get("severity") != "major")
    if not iss:
        return v.get("summary", "")[:160]
    i = iss[0]
    return f"[{i.get('severity')}] {i.get('object')}: {i.get('problem')}"[:200]


def finalize(job: Path, scene: str, dry: bool, mtime: str):
    v, cost, err = parse_out(job)
    name = scene if scene != "-" else job.name
    if v is None:
        if not dry:
            with TRIES.open("a") as f:
                f.write(f"{name}\t{mtime}\n")
            with DIGEST.open("a") as f:
                f.write(f"{utc()}\t{name}\tERROR\tcost={cost}\t{err}\n")
        print(f"error\t{cost}\t{err}")
        return
    info = json.loads((job / "job.json").read_text())
    v.update(scene_id=name, reviewer="claude-sonnet-5-5 (Claude Code CLI on E, automatic visual reviewer)",
             reviewed_at=utc(), inputs={k: info.get(k) for k in ("mode", "beside", "ref", "sim")},
             cost_usd=cost)
    vp = job / "verdict.json"
    vp.write_text(json.dumps(v, indent=1, ensure_ascii=False))
    if not dry:
        (HERE / "verdicts").mkdir(exist_ok=True)
        vp = HERE / "verdicts" / f"{name}__{v['reviewed_at'].replace(':', '')}.json"
        vp.write_text(json.dumps(v, indent=1, ensure_ascii=False))
        d = NAS / name
        (d / "VISUAL_REVIEW.json").write_text(json.dumps(v, indent=1, ensure_ascii=False))
        if v["verdict"] == "flag":
            nr = d / "NEEDS_REVIEW.md"
            if not nr.exists():
                lines = [f"Flagged by the automatic visual reviewer (Claude Sonnet on E), {v['reviewed_at']}:", ""]
                lines += [f"- {i.get('object')}: {i.get('problem')}" for i in v["issues"] if i["severity"] == "major"]
                lines += ["", "A fix is queued on E (aux lane).", ""]
                with open(nr, "x") as f:
                    f.write("\n".join(lines))
            QUEUE.parent.mkdir(parents=True, exist_ok=True)
            with QUEUE.open("a") as f:
                f.write(f"{name}\tvisual\t{vp}\n")
        with STATE.open("a") as f:
            f.write(f"{name}\t{mtime}\t{v['verdict']}\t{v['reviewed_at']}\n")
        with DIGEST.open("a") as f:
            f.write(f"{v['reviewed_at']}\t{name}\t{v['verdict']}\tcost={cost}\t{top_issue(v)}\n")
    print(f"{v['verdict']}\t{cost}\t{top_issue(v)}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "scan":
        scan(int(sys.argv[2]))
    elif cmd == "finalize":
        finalize(Path(sys.argv[2]), sys.argv[3], "--dry" in sys.argv,
                 next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--mtime=")), "0"))
