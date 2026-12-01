"""Re-score Level 2 doability per scene with two groupings of the task's checks into operations (2026-11-12).

STRICT (as before, group_ops autoscore): same measure/op/value/target AND geometrically identical objects
    (same mesh point count and extents within 1 mm); mechanisms: same type + params.
BY ACTION TYPE (new): same measure/op/value/target AND the same kind of action:
    rigid objects of similar size and weight (largest extent and mass each within 2x of the group's first member),
    deformables of the same kind (cloth/film/rod/...), mechanisms of the same type driven to the same state.
An operation (group) is SHOWN if any check in it passed in any VALID run of the scene (full-task Level 2, Level 2a,
single-operation level2op, or the graph-as-policy operator's <sid>__level2gap_g<K> twins, 2026-11-12). Reported separately for the strict and the relaxed palm rule.

    python3 rescore_loose.py [sid ...]      (default: every scene with Level 2 twins on this VM)
Writes ~/rss/rescore/<sid>.json and prints one TSV line per scene."""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / "rss"))
import group_ops  # noqa: E402
from pxr import Usd, UsdGeom, UsdPhysics  # noqa: E402

RSS = Path.home() / "rss"
LIVE = RSS / "robosimstudio/examples/live/twins"
OUT = RSS / "rescore"; OUT.mkdir(exist_ok=True)


def find_twin_bundle(sid):
    twin = next((LIVE / f"{sid}__{s}" for s in ("level2", "level2a", "level1") if (LIVE / f"{sid}__{s}" / "task.json").exists()), None)
    if twin is None:
        twin = next((d for d in sorted(LIVE.glob(f"{sid}__level2op*")) + sorted(LIVE.glob(f"{sid}__level2gap*"))
                     if (d / "task.json").exists()), None)
    cands = [LIVE / f"{sid}__isaac"] + [RSS / f"doab_{l}" / sid / "src/isaac" for l in ("level2", "level2a", "level1", "level2op")]
    cands += sorted((RSS / "doab_level2gap").glob(f"{sid}__g*/src/isaac"))
    bundle = next((b for b in cands if (b / "manifest.json").exists() and (b / "scene.usda").exists()), None)
    return twin, bundle


def obj_mass_extent(name, stage, ti):
    prims = group_ops.prims_for(name, stage, ti)
    if not prims:
        return None
    mass, lo, hi = 0.0, None, None
    cache = UsdGeom.BBoxCache(0, ["default", "render", "proxy", "guide"])
    for path in prims:
        p = stage.GetPrimAtPath(path)
        rng = cache.ComputeWorldBound(p).ComputeAlignedRange()
        if not rng.IsEmpty():
            a, b = list(rng.GetMin()), list(rng.GetMax())
            lo = a if lo is None else [min(x, y) for x, y in zip(lo, a)]
            hi = b if hi is None else [max(x, y) for x, y in zip(hi, b)]
        m = 0.0
        for q in Usd.PrimRange(p):
            if q.HasAPI(UsdPhysics.MassAPI):
                v = UsdPhysics.MassAPI(q).GetMassAttr().Get()
                if v:
                    m += float(v)
        mass += m
    if lo is None:
        return None
    ext = [h - l for h, l in zip(hi, lo)]
    if mass <= 0:  # no authored mass: bounding-box volume at 500 kg/m^3 (only used for the 2x comparison)
        mass = max(ext[0] * ext[1] * ext[2], 1e-9) * 500.0
    return max(ext), mass


def soft_kind(name, man):
    for d in man.get("deformables", []) or man.get("soft_bodies", []) or []:
        if isinstance(d, dict) and d.get("name") == name:
            return d.get("kind") or d.get("type") or "soft"
    return None


def mech_type(name, man):
    for d in man.get("mechanisms", []) or []:
        if d.get("name") == name:
            return d.get("type")
    return None


def groupings(twin, bundle):
    task, stage, man, ti = group_ops.load(twin, bundle)
    strict, loose_keys, loose = {}, [], {}
    for i, c in enumerate(task):
        a = (c.get("args") or {}).get("a")
        base = (c["measure"], c.get("op"), json.dumps(c.get("value")), json.dumps((c.get("args") or {}).get("b")))
        sig = group_ops.mech_sig(a, man, stage, ti) if c["measure"] == "mechanism_state" else group_ops.signature(a, stage, ti)
        strict.setdefault(base + (json.dumps(sig, default=str) if sig is not None else f"unique:{a}",), []).append(i)
        # by action type
        if c["measure"] == "mechanism_state":
            key = base + (f"mech:{mech_type(a, man)}",)
            loose.setdefault(key, []).append(i); continue
        sk = soft_kind(a, man)
        if sk:
            key = base + (f"soft:{sk}",)
            loose.setdefault(key, []).append(i); continue
        me = obj_mass_extent(a, stage, ti)
        if me is None:
            loose.setdefault(base + (f"unique:{a}",), []).append(i); continue
        placed = False
        for k, (ext0, m0) in loose_keys:
            if k[:4] == base and 0.5 <= me[0] / ext0 <= 2.0 and 0.5 <= me[1] / m0 <= 2.0:
                loose[k].append(i); placed = True; break
        if not placed:
            k = base + (f"rigid:{a}",)
            loose_keys.append((k, me)); loose[k] = [i]
    return task, list(strict.values()), list(loose.values())


def ckey(c):
    return json.dumps({k: c.get(k) for k in ("measure", "args", "op", "value")}, sort_keys=True)


def passes(sid, task, strict):
    """Union of passed task-check indices over valid runs, per palm rule. A single-operation run (twin
    <sid>__level2op_gK) starts with the OTHER operations already applied, so only group K's checks count from it."""
    import re
    idx = {ckey(c): i for i, c in enumerate(task)}
    got = {"strict": {}, "relaxed": {}}
    nruns = 0
    # live twins (full-task L2 / L2a / level2op) plus deterministic-planner runs (doab_level2plan/<sid>__g<K>),
    # which are single-operation runs too: only group K's checks count from them
    dirs = [(d, "doability/**/level2_result.json") for d in sorted(LIVE.glob(f"{sid}__level2*"))]
    dirs += [(d, "level2op_plan*/level2_result.json") for d in sorted((RSS / "doab_level2plan").glob(f"{sid}__g*"))]
    for d, pat in dirs:
        if d.name.endswith(".old") or ".old_" in d.name:
            continue
        # level2op (agent) and level2gap (graph-as-policy operator) single-operation twins, planner work dirs
        m = re.search(r"__level2(?:op|gap)_g(\d+)$", d.name) or re.search(r"__g(\d+)$", d.name)
        allowed = set(strict[int(m.group(1))]) if m and int(m.group(1)) < len(strict) else (set() if m else None)
        for f in d.glob(pat):
            try:
                r = json.loads(f.read_text())
            except Exception:
                continue
            pre = set()  # level2gap: group checks that already passed before any action demonstrate nothing
            if (f.parent / "gap_nodes.json").exists():
                try:
                    pre = set(json.loads((f.parent / "gap_nodes.json").read_text()).get("pre_passed") or [])
                except Exception:
                    pre = set()
            if r.get("finite") is False:
                continue
            vs = r.get("valid_strict", r.get("valid"))
            vr = r.get("valid_relaxed")
            if vr is None:
                vr = vs  # old runs: strict-valid implies relaxed-valid; strict-invalid is unknown -> not counted
            nruns += 1
            for c in r.get("checks", []):
                if not c.get("pass"):
                    continue
                i = idx.get(ckey(c.get("check", {})))
                if i is None or (allowed is not None and i not in allowed) or i in pre:
                    continue
                run = str(f.relative_to(LIVE)) if f.is_relative_to(LIVE) else str(f.relative_to(RSS))
                if vs:
                    got["strict"].setdefault(i, run)
                if vr:
                    got["relaxed"].setdefault(i, run)
    return got, nruns


def describe(task, g):
    c = task[g[0]]; a = (c.get("args") or {})
    objs = sorted({(task[i].get("args") or {}).get("a") for i in g})
    return f"{c['measure']}({','.join(objs[:4])}{'...' if len(objs) > 4 else ''} -> {a.get('b')}) {c.get('op')} {c.get('value')} [{len(g)} checks]"


def score(sid):
    twin, bundle = find_twin_bundle(sid)
    if twin is None or bundle is None:
        return {"scene": sid, "error": f"twin={twin} bundle={bundle}"}
    task, strict, loose = groupings(twin, bundle)
    got, nruns = passes(sid, task, strict)
    res = {"scene": sid, "checks": len(task), "valid_runs_seen": nruns}
    for gname, gs in (("strict", strict), ("by_action", loose)):
        for rule in ("strict", "relaxed"):
            ok = got[rule]
            shown = [g for g in gs if any(i in ok for i in g)]
            res[f"{gname}_groups"] = len(gs)
            res[f"{gname}__palm_{rule}"] = {
                "shown": len(shown), "of": len(gs), "all_shown": len(shown) == len(gs) and len(gs) > 0,
                "missing": [describe(task, g) for g in gs if g not in shown]}
    res["full_task_any_run"] = {r: len(got[r]) == len(task) for r in got}
    (OUT / f"{sid}.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    sids = sys.argv[1:] or sorted({p.name.split("__level2")[0] for p in LIVE.glob("*__level2*")})
    print("scene\tchecks\tstrict_groups\tstrict_shown(palm strict/relaxed)\tby_action_groups\tby_action_shown(palm strict/relaxed)")
    for s in sids:
        try:
            r = score(s)
        except Exception as e:
            r = {"scene": s, "error": f"{e.__class__.__name__}: {e}"}
        if "error" in r:
            print(f"{s}\tERROR {r['error'][:150]}"); continue
        a, b = r["strict__palm_strict"], r["strict__palm_relaxed"]
        c, d = r["by_action__palm_strict"], r["by_action__palm_relaxed"]
        print(f"{s}\t{r['checks']}\t{a['of']}\t{a['shown']}/{b['shown']}\t{c['of']}\t{c['shown']}/{d['shown']}")
