"""Run one operation group of a scene through its authored graph, deterministically in Isaac (no LLM in the loop).

    <rss venv python> run_gap.py SID K [--graph SCENE_GRAPH_DIR] [--record] [--palm-rule strict] [--upload]
                                     [--author-if-missing] [--film auto|none|DIR]

1. Inputs as planner.py: twin + bundle (+ Level 1 goal.json, L2a runs) from this VM's live twins or the bucket.
   Bag scenes (--film auto): the film re-export (gs://.../film_reexport/out/<sid>, else the cap0.2 staging copy
   gs://.../migrate/level2gap_film_cap0.2/<sid>) overlays scene.usda + manifest.json: shipped exports let items
   fall through film.
2. Start state for group K: ~/rss/op_start.py --settle-check (the level2op rules). Refused -> result start_refused.
3. Graph: ~/rss/doab_level2gap/<sid>/graph/workflow.json (author.py; --author-if-missing writes it for K only),
   validated (graph_check.py) and cut to group K's retry chain.
4. level2.py --routine routine_gap.py (gap.execute on the physics thread, guards on), --grippers from the graph.
5. Twin <sid>__level2gap_g<K> (copy of the twin) holds doability/level2gap_run<N>/{level2_result.json,
   level2_log.json, gap_nodes.json, take.mp4} -> rescore_loose.py counts group K's checks from it.
   result.json (level2op format + failure_label + per-node labels) in ~/rss/doab_level2gap/<sid>__g<K>/ and in the
   twin's doability/level2gap_result.json; --upload copies it to gs://.../from_gcp/doability_level2gap/<sid>__g<K>/
   and the video to gs://.../from_gcp/videos/<sid>__level2gap_g<K>.mp4."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
RSS = HOME / "rss"
HERE = Path(__file__).resolve().parent
L2 = RSS / "isaac_doab" / "level2"
sys.path[:0] = [str(L2), str(RSS), str(HERE)]
import planner as PL  # noqa: E402  (fetch_inputs, sh, guard_reason)
import hashlib  # noqa: E402
import moved_groups as MG  # noqa: E402

LIVE = Path(os.environ.get("LEVEL2GAP_LIVE", str(RSS / "robosimstudio" / "examples" / "live" / "twins")))  # dev: own
B = "gs://rss-frozen1000-sync"
ISAAC_PY = str(RSS / "isaac" / "bin" / "python")
ISAAC_REAL = str(RSS / "isaac" / "bin" / "python.real")
RSS_PY = str(RSS / "robosimstudio" / ".venv" / "bin" / "python")
GAP_SRC = os.environ.get("GAP_SRC", str(RSS / "gap_src" / "graph-as-policy"))
ROOT = Path(os.environ.get("LEVEL2GAP_ROOT", str(RSS / "doab_level2gap")))   # dev validation uses its own root
# released task.json reference (task re-sync guard): a table sid<TAB>url|path (coordinator overrides, e.g. scenes the
# release agent holds -> their fixes_staged copy), else the NAS-release mirror, else the fleet's to_gcp copy
TASK_REF = os.environ.get("LEVEL2GAP_TASK_REF", f"{B}/level2gap/released_tasks.tsv")


def sh(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)


def film_bundle(sid, bundle, work, mode):
    if mode == "none":
        return bundle, None
    src = None
    if mode not in ("auto",):
        src = Path(mode)
    else:
        # only an ACCEPTED film re-export (coordinator 2026-11-12); no staging copies
        urls = [f"{B}/film_reexport/out/{sid}"]
        if sh(["gcloud", "storage", "ls", f"{urls[0]}/ACCEPTED"]).returncode != 0:
            urls = []
        for url in urls:
            d = work / "src" / ("film_" + url.split("/")[-2])
            if not (d / "scene.usda").exists():
                d.mkdir(parents=True, exist_ok=True)
                sh(["gcloud", "storage", "rsync", "-r", url, d])
            for cand in (d, d / "isaac"):
                if (cand / "scene.usda").exists() and (cand / "manifest.json").exists():
                    src = cand
                    break
            if src:
                break
            shutil.rmtree(d, ignore_errors=True)
    if not src:
        return bundle, None
    out = work / "src" / "isaac_film"
    if not out.exists():
        shutil.copytree(bundle, out)
    for f in ("scene.usda", "manifest.json"):
        shutil.copy(src / f, out / f)
    return out, str(src)


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def released_task_ref(sid):
    """(url or local path, source) of the RELEASED task.json for sid, or (None, why). The NAS (Usable_Scenes_1278,
    RELEASE_LOG.tsv) is not reachable from the VMs: its task.json files are mirrored to gs://.../level2gap/
    released_task/<sid>/task.json by publish_released_tasks.py (laptop)."""
    txt = ""
    if TASK_REF.startswith("gs://"):
        r = sh(["gcloud", "storage", "cat", TASK_REF])
        txt = r.stdout if r.returncode == 0 else ""
    elif Path(TASK_REF).exists():
        txt = Path(TASK_REF).read_text()
    for ln in txt.splitlines():
        f = ln.rstrip("\n").split("\t")
        if len(f) >= 2 and f[0].strip() == sid and f[1].strip():
            return f[1].strip(), "table " + TASK_REF
    cands = [(f"{B}/level2gap/released_task/{sid}/task.json", "NAS release mirror"),
             (f"{B}/to_gcp/doability/{sid}/twin/task.json", "to_gcp fleet copy (not NAS-verified)")]
    for u, why in cands:     # one ls per URL: gcloud lists nothing when any URL of a multi-URL ls is missing
        if u in sh(["gcloud", "storage", "ls", u]).stdout.split():
            return u, why
    return None, "no released task.json reference found"


def task_resync(sid, twin, work):
    """Task re-sync guard (coordinator item c): the twin's task.json must equal the released one; re-sync if not.
    Returns a record for result.json."""
    ref, src = released_task_ref(sid)
    tj = Path(twin) / "task.json"
    rec = {"source": src, "ref": ref, "local_sha256": _sha(tj)[:16] if tj.exists() else None}
    if ref is None:
        rec["status"] = "unverified"
        return rec
    tmp = work / "released_task.json"
    if ref.startswith("gs://"):
        r = sh(["gcloud", "storage", "cp", ref, tmp])
        if r.returncode or not tmp.exists():
            rec.update(status="unverified", error=(r.stderr or "")[-300:])
            return rec
    else:
        shutil.copy(ref, tmp)
    try:
        json.loads(tmp.read_text())["success"]["checks"]
    except Exception as exc:  # noqa: BLE001
        rec.update(status="unverified", error=f"reference unreadable: {type(exc).__name__}: {exc}")
        return rec
    rec["released_sha256"] = _sha(tmp)[:16]
    if rec["released_sha256"] == rec["local_sha256"]:
        rec["status"] = "in_sync"
        return rec
    if "not NAS-verified" in str(src):
        # L2g: never overwrite a twin from an unverified copy (it could revert a newer fixer-staged / released task);
        # only the coordinator table or the NAS mirror re-syncs
        rec["status"] = "differs_unverified_ref"
        return rec
    if tj.exists():
        shutil.copy(tj, work / f"task.json.pre_resync_{rec['local_sha256'][:8]}")
    shutil.copy(tmp, tj)
    rec["status"] = "resynced"
    return rec


def facts_and_graph(sid, k, twin, bundle, goal, a, gdir):
    facts = gdir / "facts.json"
    if not facts.exists():
        r = sh([RSS_PY, HERE / "scene_facts.py", twin, bundle, facts, "--goal", goal, "--targets", str(k),
                "--sid", sid])
        if r.returncode:
            raise RuntimeError("scene_facts: " + (r.stdout + r.stderr)[-600:])
    if not (gdir / "workflow.json").exists():
        if not a.author_if_missing:
            raise RuntimeError(f"no graph at {gdir}/workflow.json (run author.py, or --author-if-missing)")
        r = sh([ISAAC_REAL, HERE / "author.py", facts, gdir, "--key", a.key] + (["--template-only"] if a.template_only else []))
        if r.returncode or not (gdir / "workflow.json").exists():
            raise RuntimeError("author: " + (r.stdout + r.stderr)[-600:])
    return json.loads(facts.read_text())


def run_once(sid, k, a):
    work = ROOT / f"{sid}__g{k}"
    work.mkdir(parents=True, exist_ok=True)
    res = {"scene": sid, "group": k, "planner": "level2gap (graph-as-policy, deterministic execution)",
           "started": time.strftime("%FT%T"), "pass_strict": False, "pass_relaxed": False, "pass": False,
           "runs": [], "failure_label": None, "failure_reason": None}

    def done(label, detail):
        res.update(failure_label=label, failure_reason=label, detail=str(detail)[:800], finished=time.strftime("%FT%T"))
        (work / "result.json").write_text(json.dumps(res, indent=1, default=str))
        return res

    twin, bundle, goal_f, l2a = PL.fetch_inputs(sid, work)
    # the twin's run/ dir (its own output dir: some scene.py write run/build_stack.txt while building, 019fe71c) is
    # empty in the bucket, so the rsync never creates it -> every Isaac start crashed with FileNotFoundError
    (Path(twin) / "run").mkdir(parents=True, exist_ok=True)
    if not a.no_task_sync:
        res["task_sync"] = task_resync(sid, twin, work)
    if not goal_f.exists():
        goal_f.write_text(json.dumps({"poses": {}, "joints": {}, "mechanisms": {}}))
        res["note"] = "no Level 1 goal.json: scene start state for every other group"
    # sibling bundle for rescore_loose (dq.py does the same)
    if not (LIVE / f"{sid}__isaac" / "manifest.json").exists():
        shutil.copytree(bundle, LIVE / f"{sid}__isaac", dirs_exist_ok=True)
    gdir = Path(a.graph) if a.graph else ROOT / sid / "graph"
    gdir.mkdir(parents=True, exist_ok=True)
    try:
        facts = facts_and_graph(sid, k, twin, bundle, goal_f, a, gdir)
    except Exception as exc:  # noqa: BLE001
        return done("graph", f"{type(exc).__name__}: {exc}")
    if facts.get("task_sha256") and facts["task_sha256"][:16] != _sha(Path(twin) / "task.json")[:16]:
        res["facts_task_changed"] = True     # authored against another task.json: numbering / predicate checks below
    n_l1 = len(facts["strict_groups"])
    moved = None
    if k >= n_l1:                            # a moved Level 2 group (task level2_checks_*), moved_groups.py
        moved = next((g for g in facts.get("moved_groups") or [] if g.get("group") == k), None)
        if moved is None:
            return done("graph", f"group {k}: not a Level 1 group ({n_l1}) nor a moved group in the facts")
        res.update(kind="moved", moved_key=moved["key"], moved_predicate=moved["predicate"])
    try:
        res["author"] = {x: json.loads((gdir / "author.json").read_text()).get(x)
                         for x in ("authored_by", "cost_usd", "model")}
    except Exception:  # noqa: BLE001
        pass
    bundle_run, film_src = film_bundle(sid, bundle, work, a.film)
    if film_src:
        res["film_export"] = film_src
    else:
        # a film re-export scene without an ACCEPTED export runs on the old bundle: tag it (re-run when accepted)
        films = sh(["gcloud", "storage", "cat", f"{B}/level2gap/film_scenes.txt"]).stdout.split()
        if sid in films:
            res["pre_film_bundle"] = True
    # start state (op_start rules, settle probe in Isaac)
    start_f = work / "start_goal.json"
    if start_f.exists():
        start_f.unlink()
    # op_start numbers groups from the CURRENT twin/bundle (l2op_common.groups); the graph was authored against
    # facts["strict_groups"]. If the numbering moved (re-export, renames), run op_start on the group with the
    # authored checks, never on whatever now sits at index k (d40ab1d1 g11/g17/g26 were judged on other checks).
    k_start = k
    want = sorted(facts["strict_groups"][k]) if k < n_l1 else []
    r = sh([RSS_PY, "-c", "import sys, json; sys.path.insert(0, sys.argv[3]); import l2op_common as C; "
            "print(json.dumps(C.groups(sys.argv[1], sys.argv[2])[0]))", twin, bundle_run, RSS])
    try:
        gs_now = json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:  # noqa: BLE001
        gs_now = None
    mcur = None
    if moved is not None:
        # the authored predicate in the CURRENT task.json (moved numbering follows the L1 group count)
        task_now = json.loads((Path(twin) / "task.json").read_text())
        mcur = MG.find(task_now, len(gs_now) if gs_now is not None else n_l1, moved["key"], moved["predicate"])
        if mcur is None:
            return done("graph", f"moved predicate {moved['key']}[{moved['predicate']}] is no longer in task.json")
        if mcur["checks"] != moved["checks"]:
            return done("graph", f"moved predicate {moved['predicate']} changed since authoring; re-author")
        if mcur["unreadable"]:
            return done("unscored", f"moved entry {moved['predicate']} has no check / checks (reported, never passed)")
        # start = the released initial state (scene start, nothing pre-done): history / round-trip predicates may
        # end where they start, so no final-state triviality test here; level2.py's start guards (latches skip the
        # start run, holds_at_start) decide triviality
        start = {"poses": {}, "joints": {}, "mechanisms": {},
                 "_meta": {"group": k, "checks": [], "kind": "moved", "moved": {"key": mcur["key"],
                           "predicate": mcur["predicate"]}, "operation": MG.describe(mcur),
                           "done_rule": "released initial state (moved Level 2 group: nothing pre-done)"}}
        start_f.write_text(json.dumps(start, indent=1))
        if not a.no_settle_check:
            r = sh([RSS_PY, "-c", "import sys, json; sys.path.insert(0, sys.argv[4]); import op_start as O; "
                    "ok, info = O.settle_check(sys.argv[1], sys.argv[2], sys.argv[3]); "
                    "[info.pop(x, None) for x in ('final_poses', 'moved_all', 'mechanism_states_end')]; "
                    "print(json.dumps({'ok': ok, 'info': info}, default=str))", bundle_run, twin, start_f, RSS])
            try:
                sc = json.loads(r.stdout.strip().splitlines()[-1])
            except Exception:  # noqa: BLE001
                sc = {"ok": False, "info": {"reason": (r.stdout + r.stderr)[-400:]}}
            start["_meta"]["settle_check"] = sc["info"]
            start_f.write_text(json.dumps(start, indent=1))
            if not sc["ok"]:
                return done("start_refused", f"settle check of the released start: {sc['info'].get('reason')}")
    elif gs_now is not None and not (k < len(gs_now) and sorted(gs_now[k]) == want):
        hit = [j for j, g in enumerate(gs_now) if sorted(g) == want]
        if not hit:
            return done("graph", f"group numbering changed since authoring: checks {want} are no longer one group "
                                 f"({len(gs_now)} groups now, {len(facts['strict_groups'])} authored); re-author")
        k_start = hit[0]
        res["op_start_group"] = k_start
    # holds_at_start invariants (coordinator 2026-11-15 19:26Z, decision A): a group whose checks ALL hold at the
    # start ("stays as it is", 019fe71c seg3 g1/g2) is no operation of its own. Its checks are judged at the end of
    # every operative group of the scene (all must pass there too); the group itself reports 'invariant'.
    # No check is dropped. A scene without any operative group keeps its groups as they are (start_trivial).
    invariants = []
    if mcur is None:
        task_all = json.loads((Path(twin) / "task.json").read_text())["success"]["checks"]
        gl = gs_now if gs_now is not None else facts["strict_groups"]

        def _inv(g):
            return bool(g) and all(i < len(task_all) and task_all[i].get("holds_at_start") is True for i in g)
        inv_groups = [j for j, g in enumerate(gl) if _inv(g)]
        op_groups = [j for j, g in enumerate(gl) if not _inv(g)]
        if op_groups and k_start in inv_groups:
            res.update(checks=sorted(gl[k_start]), invariant_of=op_groups)
            return done("invariant", f"every check of group {k_start} holds at the start (holds_at_start): judged "
                                     f"as an invariant at the end of operative group(s) {op_groups}, not run alone")
        if inv_groups and k_start in op_groups:
            invariants = sorted(i for j in inv_groups for i in gl[j])
            res["invariants"] = invariants
    if mcur is None:
        r = sh([RSS_PY, RSS / "op_start.py", twin, bundle_run, k_start, goal_f, "--out", start_f]
               + (["--l2a", l2a] if l2a else []) + ([] if a.no_settle_check else ["--settle-check"]))
        if r.returncode or not start_f.exists():
            return done("start_refused", "op_start: " + (r.stdout + r.stderr).strip()[-600:])
        start = json.loads(start_f.read_text())
    group_checks = [] if mcur is not None else ((start.get("_meta") or {}).get("checks") or facts["strict_groups"][k])
    res.update(checks=group_checks, operation=(start.get("_meta") or {}).get("operation"))
    # graph: validate the scene graph, cut out group K
    wf = json.loads((gdir / "workflow.json").read_text())
    run_n = 1 + max([int(p.name.rsplit("run", 1)[-1]) for p in (LIVE / f"{sid}__level2gap_g{k}" / "doability").glob(
        "level2gap_run*") if p.name.rsplit("run", 1)[-1].isdigit()] or [0])
    tw = LIVE / f"{sid}__level2gap_g{k}"
    if not (tw / "task.json").exists():
        shutil.copytree(twin, tw, symlinks=True, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("doability", "run", "*.mp4"))
    (tw / "run").mkdir(parents=True, exist_ok=True)   # copied without the source run/ outputs; scene.py may write there
    if _sha(tw / "task.json") != _sha(Path(twin) / "task.json"):   # an older gap twin keeps a stale task.json
        shutil.copy(Path(twin) / "task.json", tw / "task.json")
        res.setdefault("task_sync", {})["gap_twin_task_replaced"] = True
    out = tw / "doability" / f"level2gap_run{run_n}"
    out.mkdir(parents=True, exist_ok=True)
    gk = out / "graph"
    facts_k = dict(facts, target_groups=[k])
    (out / "facts_k.json").write_text(json.dumps(facts_k))
    r = sh([ISAAC_REAL, HERE / "graph_check.py", gdir, out / "facts_k.json"], env=dict(os.environ, GAP_SRC=GAP_SRC))
    try:
        chk = json.loads(r.stdout)
    except Exception:  # noqa: BLE001
        chk = {"ok": False, "errors": [(r.stdout + r.stderr)[-500:]]}
    if not chk.get("ok"):
        return done("graph", "graph_check: " + "; ".join(chk.get("errors", [])[:5]))
    r = sh([ISAAC_REAL, HERE / "graph_check.py", gdir, out / "facts_k.json", "--extract", k, gk])
    if not (gk / "workflow.json").exists():
        return done("graph", "extract: " + (r.stdout + r.stderr)[-400:])
    ngr = int((wf.get("meta") or {}).get("grippers") or 2)
    ngr = max(1, min(4, ngr))
    task = json.loads((Path(twin) / "task.json").read_text())["success"]["checks"]
    ctx = {"workflow": str(gk), "gap_src": GAP_SRC, "level2_dir": str(L2), "level2gap_dir": str(HERE),
           "task_checks": task, "group_checks": group_checks, "group": k,
           "l1_goal": json.loads(goal_f.read_text()), "out": str(out),
           "moved": {"key": mcur["key"], "predicate": mcur["predicate"], "checks": mcur["checks"]} if mcur else None}
    (out / "gap_ctx.json").write_text(json.dumps(ctx, default=str))
    harness = Path(os.environ["LEVEL2GAP_HARNESS"]) if os.environ.get("LEVEL2GAP_HARNESS") else (
        HERE / "level2_parkfix.py" if a.park_fix else L2 / "level2.py")
    res["harness"] = harness.name
    cmd = [ISAAC_PY, harness, "--bundle", bundle_run, "--twin", tw, "--start-state", start_f,
           "--routine", HERE / "routine_gap.py", "--out", out, "--grippers", ngr, "--max-seconds", a.max_seconds,
           "--max-wall", max(600.0, a.timeout - 600.0),   # routine budget ends inside the runner timeout: judged
           "--palm-rule", a.palm_rule]
    if a.record:
        cmd.append("--record")
    # HOLD operations (the task's final state is a held object): judge while holding; listed by the fixer/coordinator
    # in gs://.../level2gap/hold_ops.txt as <sid>__g<K>, or flagged in the graph's meta
    holds = sh(["gcloud", "storage", "cat", f"{B}/level2gap/hold_ops.txt"]).stdout.split()
    # also: a bare <sid> line (every op of that scene), and any op whose checks measure held_by (coordinator
    # 2026-11-13: HOLD ops from the eval triage, e.g. 1e6e342c camera, a176627b chips)
    measures = set()
    _ck = facts.get("checks") or []
    for i in group_checks:
        c = _ck.get(str(i)) if isinstance(_ck, dict) else (_ck[i] if isinstance(_ck, list) and i < len(_ck) else None)
        if isinstance(c, dict):
            measures.add(str(c.get("measure", "")))
    if f"{sid}__g{k}" in holds or sid in holds or "held_by" in measures or (wf.get("meta") or {}).get("judge_holding"):
        cmd.append("--judge-holding")
        res["judge_holding"] = True
    env = dict(os.environ, OMNI_KIT_ACCEPT_EULA="YES", GAP_CTX=str(out / "gap_ctx.json"))
    t0 = time.time()
    with open(out.parent / f"{out.name}.log", "w") as f:
        try:
            p = subprocess.run([str(c) for c in cmd], stdout=f, stderr=subprocess.STDOUT, env=env, timeout=a.timeout)
            rc = p.returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
    wall = round(time.time() - t0, 1)
    try:
        j = json.loads((out / "level2_result.json").read_text())
    except Exception:  # noqa: BLE001
        j = {}
    try:
        gn = json.loads((out / "gap_nodes.json").read_text())
    except Exception:  # noqa: BLE001
        gn = {}
    chk_ = j.get("checks") or []
    pre = set(gn.get("pre_passed") or [])
    res["pre_passed"] = sorted(pre)
    ok = any(chk_[i].get("pass") for i in group_checks if i < len(chk_) and i not in pre)
    fin = j.get("finite") is not False
    vs = j.get("valid_strict", j.get("valid")) is True
    vr = j.get("valid_relaxed") is True
    mj = None
    if mcur is not None:   # judged by level2.py's level2_checks rows: EVERY row of the predicate pass True
        mj = MG.judge(j.get("level2_checks"), mcur, fin, vs, vr)
        ok = mj["ok"]
        res["moved_verdict"] = mj
    nodes = gn.get("nodes") or []
    res["runs"].append({"run": out.name, "grippers": ngr, "rc": rc, "wall_s": wall, "op_check_passes": bool(ok),
                        "valid_strict": vs, "valid_relaxed": vr, "palm_rule": j.get("palm_rule"),
                        "invalid_reasons": (j.get("invalid_reasons_strict") or j.get("invalid_reasons") or [])[:3],
                        "finger_force_peak_n": j.get("finger_force_peak_n"), "budget_exceeded": j.get("budget_exceeded"),
                        "graph_exit": gn.get("exit_status"), "graph_label": gn.get("label"),
                        "video": str(out / "take.mp4") if (out / "take.mp4").exists() else None})
    res["nodes"] = [{x: n.get(x) for x in ("node", "tool", "ok", "label", "detail", "t0", "t1")} for n in nodes]
    res["tries"] = sorted({str(n.get("node", "")).split(".")[0] for n in nodes if n.get("node")})
    # holds_at_start invariants of the scene: each must pass at the end of this operation (a missing value fails)
    inv_ok = all(i < len(chk_) and chk_[i].get("pass") is True for i in invariants)
    if invariants:
        res["invariant_values"] = {i: (chk_[i].get("value") if i < len(chk_) else None) for i in invariants}
        res["runs"][-1]["invariants_hold"] = inv_ok
    op_ok = bool(ok)
    ok = bool(ok and inv_ok)
    res["pass_strict"] = bool(ok and fin and vs)
    res["pass_relaxed"] = bool(ok and fin and vr)
    res["pass"] = res["pass_strict"]
    res["check_values"] = ({r["predicate"]: r["value"] for r in mj["rows"]} if mj is not None
                           else {i: chk_[i].get("value") for i in group_checks if i < len(chk_)})
    # checks moved out of Level 1 (task level2_checks_*), scored by level2.py: shown only in a strict-valid, finite run
    if j.get("level2_checks"):
        res["level2_checks"] = [{"key": x.get("key"), "predicate": x.get("predicate"), "pass": x.get("pass"),
                                 "value": x.get("value"), "unscored_keys": x.get("unscored_keys"),
                                 "shown_strict": bool(x.get("pass") is True and fin and vs)} for x in j["level2_checks"]]
    if not res["pass_strict"]:
        if not j:
            lab, det = ("budget" if rc == "timeout" else "physics"), f"level2.py rc={rc}, no level2_result.json"
        elif mj is not None and mj["rows_found"] != mj["rows_expected"]:
            lab, det = "unscored", f"level2.py reported {mj['rows_found']}/{mj['rows_expected']} rows of {mcur['predicate']}"
        elif mj is not None and not mj["failed"] and mj["unscored"]:
            lab, det = "unscored", f"Level 2 has no semantics for {mj['unscored']} (never assumed passed): " + \
                str([r.get("unscored_keys") or r.get("detail") for r in mj["rows"] if r.get("pass") is None])[:500]
        elif gn.get("label") == "start_trivial":
            lab, det = "start_trivial", gn.get("detail")
        elif op_ok and vs and not inv_ok:
            lab, det = "invariant_broken", ("the operation's checks pass but a holds_at_start invariant does not hold "
                                            f"at the end: {res.get('invariant_values')}")
        elif op_ok and not vs:
            reasons = j.get("invalid_reasons_strict") or j.get("invalid_reasons")
            lab, det = "guard", PL.guard_reason(reasons) + ": " + "; ".join((reasons or [])[:2])
            ft = (j.get("palm_contacts") or {}).get("first_t")
            if ft is not None and ft < 0.3:
                det = "palm contact at the parked start pose; " + det
        elif gn.get("label"):
            lab, det = gn["label"], gn.get("detail")
        elif not vs:
            lab, det = "guard", "; ".join((j.get("invalid_reasons_strict") or [])[:2])
        elif j.get("budget_exceeded"):
            lab, det = "budget", "routine budget exceeded"
        else:
            vals = (mj["rows"] if mj is not None else [chk_[i].get("value") for i in group_checks if i < len(chk_)])
            lab, det = "physics", f"graph reported success but the judged check failed: {vals}"
        res["failure_label"], res["failure_reason"], res["detail"] = lab, lab, str(det)[:800]
    res["finished"] = time.strftime("%FT%T")
    txt = json.dumps(res, indent=1, default=str)
    (work / "result.json").write_text(txt)
    (tw / "doability" / "level2gap_result.json").write_text(txt)
    return res


def run_one(sid, k, a):
    """Up to --repeats runs of the operation (coordinator 2026-11-12: doability = any valid demonstration, so the
    union counts); stops at the first strict pass. Deterministic outcomes (graph error, refused or trivial start)
    are not repeated."""
    total = None
    for rep in range(max(1, a.repeats)):
        r = run_once(sid, k, a)
        if total is None:
            total = r
        else:
            total["runs"] += r.get("runs", [])
            total["nodes_by_run"] = total.get("nodes_by_run", [total.get("nodes")]) + [r.get("nodes")]
            for f in ("pass_strict", "pass_relaxed", "pass"):
                total[f] = bool(total.get(f)) or bool(r.get(f))
            if r.get("moved_verdict") and (r.get("pass_strict") or not total.get("moved_verdict")):
                total["moved_verdict"] = r["moved_verdict"]
            if r.get("level2_checks"):               # a moved check counts as shown if any run showed it strictly
                old = {(x["key"], x["predicate"]): x for x in total.get("level2_checks") or []}
                for x in r["level2_checks"]:
                    o = old.get((x["key"], x["predicate"]))
                    if o is None or (x["shown_strict"] and not o["shown_strict"]):
                        old[(x["key"], x["predicate"])] = x
                total["level2_checks"] = list(old.values())
            if not total["pass_strict"]:
                for f in ("failure_label", "failure_reason", "detail", "check_values", "nodes", "pre_passed"):
                    if f in r:
                        total[f] = r[f]
            total["finished"] = r.get("finished")
        # repeat only stochastic outcomes: planning failures (no grasp / no path) come out the same from the same
        # start state, and doubling them halved fleet throughput (2026-11-13)
        if total.get("pass_strict") or r.get("failure_label") in ("graph", "start_refused", "start_trivial", "invariant", "path",
                                                                  "grasp", "unscored"):
            break
    if total.get("pass_strict") or total.get("pass_relaxed"):
        total["failure_label"] = total["failure_reason"] = None if total.get("pass_strict") else total.get("failure_label")
    total["repeats_run"] = len(total.get("runs") or [])
    txt = json.dumps(total, indent=1, default=str)
    (ROOT / f"{sid}__g{k}" / "result.json").write_text(txt)
    tw = LIVE / f"{sid}__level2gap_g{k}" / "doability"
    if tw.exists():
        (tw / "level2gap_result.json").write_text(txt)
    return total


def upload(sid, k):
    work = ROOT / f"{sid}__g{k}"
    tw = LIVE / f"{sid}__level2gap_g{k}"
    dst = f"{B}/from_gcp/doability_level2gap/{sid}__g{k}"
    sh(["gcloud", "storage", "cp", work / "result.json", f"{dst}/result.json"])
    sh(["gcloud", "storage", "rsync", "-r", "-x", r".*\.mp4$|.*gap_trace/.*", tw / "doability", f"{dst}/doability"])
    vids = sorted((tw / "doability").glob("level2gap_run*/take.mp4"))
    if vids:
        sh(["gcloud", "storage", "cp", vids[-1], f"{B}/from_gcp/videos/{sid}__level2gap_g{k}.mp4"])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sid"); ap.add_argument("k", type=int)
    ap.add_argument("--graph", default=None)
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--palm-rule", default="strict", choices=("strict", "relaxed"))
    ap.add_argument("--film", default="auto")
    ap.add_argument("--author-if-missing", action="store_true")
    ap.add_argument("--template-only", action="store_true")
    ap.add_argument("--key", default=str(HOME / ".claude-rss" / "k1.env"))
    ap.add_argument("--no-settle-check", action="store_true")
    ap.add_argument("--no-task-sync", action="store_true", help="skip the released task.json re-sync guard")
    ap.add_argument("--max-seconds", type=float, default=600.0)
    ap.add_argument("--timeout", type=float, default=3600.0, help="wall s per level2.py run (routine gets 600 s less)")
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--repeats", type=int, default=2, help="runs per operation until a strict pass (union counts)")
    ap.add_argument("--park-fix", action="store_true",
                    help="run level2gap/level2_parkfix.py (parks raised above colliders; guards unchanged)")
    a = ap.parse_args(argv)
    try:
        r = run_one(a.sid, a.k, a)
    except Exception as exc:  # noqa: BLE001
        import traceback
        r = {"scene": a.sid, "group": a.k, "pass": False, "failure_label": "graph",
             "detail": f"runner error: {exc}", "traceback": traceback.format_exc()[-1500:]}
        w = ROOT / f"{a.sid}__g{a.k}"
        w.mkdir(parents=True, exist_ok=True)
        (w / "result.json").write_text(json.dumps(r, indent=1, default=str))
    if a.upload:
        upload(a.sid, a.k)
    print(json.dumps({x: r.get(x) for x in ("scene", "group", "operation", "pass_strict", "pass_relaxed",
                                             "failure_label", "detail")}, default=str), flush=True)


if __name__ == "__main__":
    main()
