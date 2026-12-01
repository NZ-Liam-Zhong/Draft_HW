"""Shared helpers for Level 2 single-operation mode (level2op): the operation groups of a scene and its L2a record.

Groups are exactly group_ops.py autoscore's (same measure/op/value/target on geometrically identical objects), in the
same order, so "group k" means the same thing in l2a_autoscore.json, the planner's queue and the level2op session.
Run with RoboSimStudio's venv python (pxr)."""
from __future__ import annotations

import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / "rss"))
import group_ops  # noqa: E402


def groups(twin, bundle):
    """[[check index, ...], ...] in autoscore order, and the task checks."""
    task, stage, man, ti = group_ops.load(twin, bundle)
    gs = {}
    for i, c in enumerate(task):
        a = (c.get("args") or {}).get("a")
        sig = (group_ops.mech_sig(a, man, stage, ti) if c["measure"] == "mechanism_state"
               else group_ops.signature(a, stage, ti))
        key = (c["measure"], c.get("op"), json.dumps(c.get("value")), json.dumps((c.get("args") or {}).get("b")),
               json.dumps(sig, default=str) if sig is not None else f"unique:{a}")
        gs.setdefault(key, []).append(i)
    return list(gs.values()), task


def describe(g, task):
    c = task[g[0]]
    args = c.get("args") or {}
    objs = sorted({str((task[i].get("args") or {}).get("a")) for i in g})
    b = args.get("b")
    tgt = b if isinstance(b, str) else ("region" if b else "")
    return (f"{c['measure']} {c.get('op')} {c.get('value')}" + (f" -> {tgt}" if tgt else "")
            + f" on {objs[0]}" + (f" (+{len(objs) - 1} identical)" if len(objs) > 1 else ""))


def l2a_runs(doab_dir):
    """Every Level 2 / 2a run under a doability folder (level2, level2_runK, level2a*, ...; not level2op runs)."""
    return sorted(p for p in glob.glob(str(Path(doab_dir) / "level2*" / "level2_result.json"))
                  if not Path(p).parent.name.startswith("level2op"))


LIVE = Path.home() / "rss" / "robosimstudio" / "examples" / "live" / "twins"


def local_runs_dir(sid):
    """A doability folder on this VM holding L2a runs, else Level 2 runs (twin folders, then dq.py outputs)."""
    for d in (LIVE / f"{sid}__level2a" / "doability", Path.home() / "rss" / "doab_level2a" / sid / "out" / "doability",
              LIVE / f"{sid}__level2" / "doability", Path.home() / "rss" / "doab_level2" / sid / "out" / "doability"):
        if l2a_runs(d):
            return d
    return None


def best_valid(results, gs):
    """The valid run showing the most groups (autoscore's rule), and the set of groups it shows."""
    best = None
    for rp in results:
        try:
            r = json.loads(Path(rp).read_text())
        except Exception:  # noqa: BLE001
            continue
        if r.get("valid") is not True or r.get("finite") is False:
            continue
        ok = {i: bool(c.get("pass")) for i, c in enumerate(r.get("checks", []))}
        shown = {k for k, g in enumerate(gs) if any(ok.get(i) for i in g)}
        cand = (len(shown), sum(ok.values()), rp, shown)
        if best is None or cand[:2] > best[:2]:
            best = cand
    return (best[2], best[3]) if best else (None, set())
