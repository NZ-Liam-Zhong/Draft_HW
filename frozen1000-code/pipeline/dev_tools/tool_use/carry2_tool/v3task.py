"""v3 CORE task adapter (l2op s1346; coordinator 2026-11-28T19:39Z: use the v3 CORE tasks for everything).
load(sid, W, base=V3) -> dict(task=<v3 task.json>, scored=<task with only measurable CORE checks>, unscored=[...],
     md5=..., url=..., goal_url=<rewrite_v3/goals/<sid>/goal.json if it exists, else None>, flags=<v3_index flags>)
install(tw, info): writes the scored v3 task as tw/task.json (released one kept as tw/task_released.json), so level2.py
scores the v3 CORE checks (doab_eval V3_MEASURES: count/fraction/side_of/apart/outside/on).
expand(checks, names): count/fraction checks -> one synthetic per-item check {measure: sub measure, args: sub args + a=item}
(items from args.items, else names matching prefix/match minus exclude), for step planning only (never scored)."""
import fnmatch, hashlib, json, re, subprocess
from pathlib import Path

V3 = "gs://rss-frozen1000-sync/scratch/rewrite_v3"


def _get(url, dst):
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    for cmd in (["gsutil", "-q", "cp", url, str(dst)], ["gcloud", "storage", "cp", url, str(dst)]):
        for _ in range(2):
            subprocess.run(cmd, capture_output=True, text=True)
            if Path(dst).exists():
                return True
    return False


def measurable(c):
    m = str(c.get("measure") or "")
    return bool(m) and not m.upper().startswith("NEEDS") and "NEEDS_" not in json.dumps(c.get("args") or {})


def load(sid, W, base=V3):
    W = Path(W)
    tf = W / "task_v3.json"
    url = f"{base}/v3/{sid}/task.json"
    if not tf.exists() and not _get(url, tf):
        return None
    raw = tf.read_bytes(); task = json.loads(raw)
    checks = (task.get("success") or {}).get("checks") or []
    keep = [c for c in checks if measurable(c)]
    scored = dict(task, success=dict(task.get("success") or {}, checks=keep))
    gdir = f"{base}/goals/{sid}"
    gl = subprocess.run(["gsutil", "ls", f"{gdir}/goal.json"], capture_output=True, text=True)
    goal_url = f"{gdir}/goal.json" if gl.returncode == 0 and "goal.json" in gl.stdout else None
    flags = ""
    ix = W / "v3_index.tsv"
    if ix.exists() or _get(f"{base}/v3_index.tsv", ix):
        for ln in ix.read_text().splitlines():
            p = ln.split("\t")
            if p and p[0] == sid:
                flags = p[5] if len(p) > 5 else ""
    return {"task": task, "scored": scored, "unscored": [c for c in checks if not measurable(c)],
            "md5": hashlib.md5(raw).hexdigest(), "url": url, "goal_url": goal_url, "flags": flags,
            "n_core": len(checks), "n_scored": len(keep)}


def install(tw, info):
    tw = Path(tw); t = tw / "task.json"
    if t.exists() and not (tw / "task_released.json").exists():
        t.rename(tw / "task_released.json")
    elif t.is_symlink():
        t.unlink()
    t.write_text(json.dumps(info["scored"], indent=1))


def _items(ar, names):
    if isinstance(ar.get("items"), list):
        return [str(x) for x in ar["items"]]
    pre, mt, ex = ar.get("prefix"), ar.get("match"), ar.get("exclude") or []
    ex = ex if isinstance(ex, list) else [ex]
    out = []
    for n in names:
        if pre and not str(n).startswith(str(pre)):
            continue
        if mt and not (fnmatch.fnmatch(n, mt) or re.search(str(mt), n)):
            continue
        if not pre and not mt:
            continue
        if any(fnmatch.fnmatch(n, e) or n == e for e in ex):
            continue
        out.append(n)
    return out


# s1434 (inbox 11-29 17:36Z): generic checks that are scored at the end only and must never create plan steps.
END_ONLY = {"no_object_off_surface"}


def expand(checks, names):
    """-> list of (orig index, check) with count/fraction replaced by their per-item sub checks."""
    out = []
    for i, c in enumerate(checks):
        m, ar = c.get("measure"), c.get("args") or {}
        if m in ("count", "fraction") and isinstance(ar.get("check"), dict):
            sub = ar["check"]
            for it in _items(ar, names):
                x = {"measure": sub.get("measure"), "args": dict(sub.get("args") or {}, a=it),
                     "op": sub.get("op"), "value": sub.get("value"), "from_count": i}
                if c.get("name") in END_ONLY:   # s1434: scored at the end only, never a pick_place step
                    x["end_only"] = True
                out.append((i, x))
            continue
        out.append((i, c))
    return out


def bundle_args(sid, W, tw, src_info):
    """s1347: how level1.py / level2.py get the task. Twin scenes: ["--twin", tw]. eval_* flat packages (no twin):
    the Isaac-native eval mode ["--task", tw/task.json (= the v3 task), "--info", doab_info.json] -- doab_info.json
    (object name -> body prim) from the L1 requalify package from_gcp/doability_level1/<sid>/doab/."""
    if (src_info or {}).get("kind") != "eval_package":
        return ["--twin", str(tw)]
    W = Path(W); info = W / "doab_info.json"
    if not info.exists():
        _get(f"gs://rss-frozen1000-sync/from_gcp/doability_level1/{sid}/doab/doab_info.json", info)
    if not info.exists():
        raise RuntimeError(f"eval package {sid}: doab_info.json not fetched")
    return ["--task", str(Path(tw) / "task.json"), "--info", str(info)]


# s1349 (coordinator 2026-11-28T20:11Z): MARGIN per check = slack of the measured value to its threshold, in the
# check's own units, signed so that > 0 = passing side (>=/>: value - thr; <=/<: thr - value). value = the grader's
# judged value (hold-window worst where the grader reports one). None when the check has no numeric value/threshold.
def margins(checks):
    out = []
    for i, c in enumerate(checks or []):
        ck = c.get("check") or {}
        op, thr, val = ck.get("op"), ck.get("value"), c.get("value")
        m = None
        try:
            if isinstance(val, bool) or isinstance(thr, bool):
                m = None
            elif op in (">=", ">"):
                m = float(val) - float(thr)
            elif op in ("<=", "<"):
                m = float(thr) - float(val)
            elif op == "==":
                m = -abs(float(val) - float(thr))
        except (TypeError, ValueError):
            m = None
        out.append({"i": i, "measure": ck.get("measure"), "args": ck.get("args"), "tier": ck.get("tier"), "op": op,
                    "threshold": thr, "value": val, "margin": None if m is None else round(m, 5), "pass": c.get("pass")})
    return out


def min_margins(lists):
    """per check index: the smallest margin over several runs (e.g. all robustness trials)."""
    best = {}
    for ms in lists:
        for m in ms or []:
            if m["margin"] is None:
                continue
            b = best.get(m["i"])
            if b is None or m["margin"] < b["margin"]:
                best[m["i"]] = dict(m)
    return [best[i] for i in sorted(best)]
