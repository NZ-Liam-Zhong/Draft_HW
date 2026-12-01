#!/usr/bin/env python3
"""Evaluator regression suite: run a candidate toolkit (doab_eval.py + level1.py ...) on golden cases.

usage:
  run_suite.py --toolkit DIR [--jobs 3] [--only ID,..] [--upload]      compare against cases.json
  run_suite.py --toolkit DIR --record [--only ID,..]                   (re)record observed values as golden

Case kinds (cases.json):
  goal / start : level1.py on the scene's saved goal (start = an empty goal: the settled start state). Per-check
                 expectations: value (with tolerance), pass flag, measurable; plus the overall verdict, and optional
                 joint_breaks_min. Pinned fields ("pinned": true) were set by hand from a reviewed bug and are never
                 overwritten by --record.
  static       : static_case.py (USD only, no sim): mechanism states before / after disabling a bond, and name
                 resolution (exact name vs a prefix namesake).
Budget: a level1 case runs under "timeout_s" (default CASE_TIMEOUT_S = 2400 s); a case's twin-build pose-map limit
                 is set through its "env" (DOAB_POSE_MAP_TIMEOUT_S) and must leave room for level1 itself.
Twin-build cache: the twin is copied fresh per run, so its twin_info.json (pose map from a full scene build) was
                 thrown away with the temp dir and a stale shipped one (version 5 on clasps_5c4a7756) was rebuilt on
                 EVERY run. A complete twin_info.json from a run is kept in twin_cache/<case id>__<md5-8 of the
                 toolkit's twin_info.py>.json and seeded into the next run's twin copy; doab_eval still accepts it only
                 when its key (scene.py + bundle manifest sha) and version match, else it rebuilds. A build whose pose
                 map failed or timed out is not kept. A twin case reports twin_info hit / built / none (eval cases: no twin).
Fails: a value outside tolerance, a changed pass flag, measurable -> UNMEASURABLE, a changed verdict, a crash.
Report: results/<md5-8>.json {"pass", "md5", "n_cases", "cases": {...}, "failed": [...]}; --upload copies it to
gs://rss-frozen1000-sync/deploy/tests/<md5-8>.json (the shared_deploy.py gate).
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = HERE / "cases"
PY = os.path.expanduser("~/rss/isaac/bin/python")
GS = "gs://rss-frozen1000-sync/deploy/tests"
CASE_TIMEOUT_S = 2400  # a level1 case's default budget ("timeout_s" per case overrides)
TWIN_CACHE = HERE / "twin_cache"
RT_FEATURES = {"rt_catch": "rot_release_rad", "rt_host_frame": "weld_dp_mm"}  # mech_runtime features (the catch release)
TI_FEATURES = {"ti_remap": "def _remap_foreign_assets("}
# cases for a feature run only on toolkits that have it (a hotfix built before the feature skips them, listed)
FEATURES = {"stamped": 'if "stamped" in args', "film_support": "FILM_SUPPORT_TOL_M", "speed_window": "SPEED_WINDOW_S", "particle_sets": "def _particle_set(", "upright_axis": "local_axis", "upright_axis_ab": '"axis_b"', "arg_refusal": "would change what is measured", "contact_trace": '"contact_trace"', "support_option": "def _support_under(", "hold_value": "hold-window worst", "joint_scope": "_joint_scope_root",
            "lever_switch": '"lever_angle"', "fill_fraction": 'if m == "fill_fraction"', "open_top": "def _open_top(", "z_extent": "z_extent(max z - min z", "history_pending": "TEMPORAL_HISTORY_ARGS",
            "height_feature_guard": "height feature/method", "wiped_with": 'if m == "wiped_with"', "name_collapse_guard": "def _check_name_collapse(", "region_any_of": '"any_of" in b', "compartments": "def _pick_compartment(",
            "cavity_follow": 'reg.get("_follow_points")', "rope_pose_map_family": 'edge_body_\\d+$", p)',
            "horizontal_project": 'args.get("horizontal_project")',
            "point_arg_guard": "POINTISH_ARG",
            "unknown_arg_guard": "def unknown_args(",
            "kgeom": "def _cylinder_containment(",
            "soft_start_frame": "def _soft_start_frame(",
            "film_inside_deformable": "def _film_inside_deformable(",
            "height_frame_world": '"_world_z"',
            "region_key_guard": "def unknown_region_keys(",
            "ring_material_pocket": "def _material_midplane_points(",
            "volume_mode": "def _volume_samples(", "film_plane_support": "FILM_PLANE_RMS_M", "plane_offset": 'method") == "plane_offset"', "articulation_tie": "def _articulation_tie(", "lever_initial_state": 'd.get("initial_state", "on")', "layer_axis": "layer_axes_errors", "hull_film": "def _collider_convex(", "reap_group": "def _reap_group_on_exit("}
LEVEL1_FEATURES = {"goal_shape": "def apply_deformable_points(", "goal_collapse": "def _written_shape_report(", "screw_carriers": "def place_screw_carriers(",
                   "name_map_flag": "name_map_degraded", "thread_damping": "rss:drive_damping",
                   "newton_grain": "import newton_level1", "strip_own_layer": "def _own_layer_nearest(", "cold_run_flag": "def _cold_run(", "start_speed_settle": "start_window_from_s", "crease": "crease_runtime", "volbind": "def volume_bind_pose("}


def md5_8(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()[:8]


def tol_of(exp: dict) -> float:
    if "tol" in exp:
        return float(exp["tol"])
    v = exp.get("value")
    return max(0.005, 0.05 * abs(v)) if isinstance(v, (int, float)) and not isinstance(v, bool) else 0.0


def run_level1(tk: Path, case: dict, work: Path) -> dict:
    sid = case["sid"]
    d = CASES / sid
    twin = work / "twin"
    if case.get("eval"):  # an Isaac-native eval package (no twin): --task / --info
        twin = None
    else:
        shutil.copytree(d / case.get("twin_dir", f"{sid}__level1"), twin, ignore=shutil.ignore_patterns("doability"))
    goal = d / "goal.json"
    if case["kind"] == "start":
        goal = work / "empty_goal.json"
        goal.write_text("{}")
    elif case.get("goal_file"):
        goal = d / case["goal_file"]
    env = {**os.environ, "OMNI_KIT_ACCEPT_EULA": "YES", "DOAB_NO_WARM": "1", **{k: os.path.expanduser(str(v).format(regress=str(HERE), cases=str(CASES))) for k, v in (case.get("env") or {}).items()}}  # per-case flags (DOAB_NEWTON_GRAIN)
    cached, seeded = (twin_cache_file(tk, case), None) if twin is not None else (None, None)
    if cached is not None and cached.exists():
        seeded = seed_twin_info(cached, twin)  # over the shipped copy: doab_eval re-checks key + version
    if case.get("eval"):
        cmd = [PY, str(tk / "level1.py"), "--bundle", str(d), "--task", str(d / "doab" / "task_rss.json"),
               "--info", str(d / "doab" / "doab_info.json"), "--goal", str(goal), "--out", str(work / "l1")]
    else:
        cmd = [PY, str(tk / "level1.py"), "--bundle", str(d / f"{sid}__isaac"), "--twin", str(twin), "--goal", str(goal),
               "--out", str(work / "l1")]
    with open(work / "l1.log", "w") as log:
        subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=env, timeout=int(case.get("timeout_s", CASE_TIMEOUT_S)))
    twin_info = keep_twin_info(twin / "twin_info.json", cached, seeded, twin) if twin is not None else None
    res = json.loads((work / "l1" / "level1_result.json").read_text())
    return {"twin_info": twin_info, "pass": res.get("pass"), "checks_pass": res.get("checks_pass"), "stable": res.get("stable"),
            "flags": {k: bool(res.get(k)) for k in ("pose_map_error", "name_map_degraded", "goal_errors")},
            "joint_breaks": len(res.get("joint_breaks") or []),
            "checks": [{"i": i, "measure": c["check"].get("measure"), "args": c["check"].get("args"),
                        "value": c.get("value"), "pass": c.get("pass"), "measurable": c.get("value") is not None,
                        "why": (c.get("detail") or {}).get("unmeasurable"),
                        "detail": {k: (c.get("detail") or {}).get(k) for k in case.get("keep_detail") or []}}
                       for i, c in enumerate(res.get("checks") or [])]}


def twin_cache_file(tk: Path, case: dict) -> Path:
    """Per case AND per twin_info.py: a changed twin_info.py (what builds the map) never reads an older build."""
    tool = tk / "twin_info.py"
    return TWIN_CACHE / f"{case['id']}__{md5_8(tool) if tool.exists() else 'none'}.json"


def seed_twin_info(cached: Path, twin: Path) -> bytes:
    """Write the cached twin_info.json into this run's twin copy, its twin-dir paths (bodies' asset files: a soft
    body's start frame is fitted from its npz) rebased from the run that built it onto this copy."""
    text = cached.read_text()
    built_in = json.loads(text).get("suite_twin_dir")
    if built_in:
        text = text.replace(json.dumps(built_in)[1:-1], json.dumps(str(twin))[1:-1])
    data = text.encode()
    (twin / "twin_info.json").write_bytes(data)
    return data


def keep_twin_info(after: Path, cached: Path, seeded: bytes | None, twin: Path) -> str:
    """'hit' when the seeded cache came back untouched, 'built' when this run built a complete one (kept), else
    'none' / 'built_incomplete' (a failed or timed-out pose map is not kept: it would be trusted on later runs)."""
    if not after.exists():
        return "none"
    data = after.read_bytes()
    if seeded is not None and data == seeded:
        return "hit"
    try:
        info = json.loads(data)
    except ValueError:
        return "none"
    if not info.get("key_sha1") or info.get("pose_map_error") or "pose_map" not in info:
        return "built_incomplete"
    info["suite_twin_dir"] = str(twin)  # rebased on the next seed (doab_eval ignores unknown keys)
    cached.parent.mkdir(exist_ok=True)
    tmp = cached.with_name(cached.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(info, indent=1))
    tmp.replace(cached)
    return "built"


def run_static(tk: Path, case: dict, work: Path) -> dict:
    spec = work / "spec.json"
    spec.write_text(json.dumps(case))
    env = {**os.environ, "OMNI_KIT_ACCEPT_EULA": "YES", "DOAB_NO_WARM": "1"}
    out = work / "static.json"
    with open(work / "static.log", "w") as log:
        subprocess.run([PY, str(HERE / "static_case.py"), str(tk), str(CASES), str(spec), str(out)], stdout=log,
                       stderr=subprocess.STDOUT, env=env, timeout=900)
    return json.loads(out.read_text())


def run_script(tk: Path, case: dict, work: Path) -> dict:
    """A scripted run (e.g. the fixer's GX011519 stamp_demo.py): argv with {doab} {out} {cases}; its --out json has
    pass and checks[] like level1_result."""
    out = work / "script.json"
    rt = tk / "level2" if (tk / "level2" / "mech_runtime.py").exists() else Path(os.path.expanduser("~/rss/isaac_doab/level2"))
    argv = [a.format(doab=str(tk), out=str(out), cases=str(CASES), py=PY, rt=str(rt)) for a in case["argv"]]
    env = {**os.environ, "OMNI_KIT_ACCEPT_EULA": "YES", "DOAB_NO_WARM": "1"}
    with open(work / "script.log", "w") as log:
        subprocess.run(argv, cwd=str(CASES / case.get("cwd", "")), stdout=log, stderr=subprocess.STDOUT, env=env,
                       timeout=1800)
    res = json.loads(out.read_text())
    if case.get("result_fields"):
        def get(d, path):
            for k in path.split("."):
                d = d.get(k) if isinstance(d, dict) else None
            return d
        return {"results": {f: get(res, f) for f in case["result_fields"]}, "runtime": str(rt)}
    return {"pass": res.get("pass"), "joint_breaks": len(res.get("joint_breaks") or []),
            "checks": [{"i": i, "measure": c["check"].get("measure"), "args": c["check"].get("args"),
                        "value": c.get("value"), "pass": c.get("pass"), "measurable": c.get("value") is not None,
                        "why": (c.get("detail") or {}).get("unmeasurable")}
                       for i, c in enumerate(res.get("checks") or [])]}


def run_unit(tk: Path, case: dict, work: Path) -> dict:
    """A geometry unit test (no sim): unit/<file> <toolkit>; each output line 'NAME ... PASS|FAIL ...'."""
    r = subprocess.run([PY, str(HERE / "unit" / case["file"]), str(tk)], capture_output=True, text=True, timeout=300)
    (work / "unit.log").write_text(r.stdout + r.stderr)
    lines = [l for l in r.stdout.splitlines() if l.startswith(case["prefix"])]
    return {"results": {l.rsplit(" PASS", 1)[0].rsplit(" FAIL", 1)[0]: ("PASS" if " PASS" in l else "FAIL") for l in lines},
            "n_lines": len(lines)}


def observe(tk: Path, case: dict) -> dict:
    work = Path(tempfile.mkdtemp(prefix=f"rg_{case['id']}_"))
    try:
        t0 = time.time()
        obs = run_static(tk, case, work) if case["kind"] == "static" else \
            run_script(tk, case, work) if case["kind"] == "script" else \
            run_unit(tk, case, work) if case["kind"] == "unit" else run_level1(tk, case, work)
        obs["seconds"] = round(time.time() - t0, 1)
        return obs
    except Exception as exc:  # noqa: BLE001
        tail = ""
        for f in ("l1.log", "static.log", "script.log", "unit.log"):
            if (work / f).exists():
                tail = (work / f).read_text()[-1500:]
        return {"error": f"{type(exc).__name__}: {exc}", "log_tail": tail}
    finally:
        shutil.rmtree(work, ignore_errors=True)


def compare(case: dict, obs: dict) -> list:
    """Problems (empty = case passes)."""
    if "error" in obs:
        return [f"crash: {obs['error']}"]
    exp = case.get("expect") or {}
    bad = []
    if case["kind"] == "unit":
        res = obs.get("results") or {}
        if obs.get("n_lines", 0) < exp.get("n_min", 1):
            bad.append(f"only {obs.get('n_lines')} test lines (want >= {exp.get('n_min', 1)})")
        bad += [f"{k}: FAIL" for k, v in res.items() if v != "PASS"]
        return bad
    if case["kind"] == "static" or (case["kind"] == "script" and case.get("result_fields")):
        for k, v in (exp.get("results") or {}).items():
            got = (obs.get("results") or {}).get(k)
            if got != v:
                bad.append(f"{k}: got {got!r}, want {v!r}")
        for k, (lo, hi) in (exp.get("ranges") or {}).items():
            got = (obs.get("results") or {}).get(k)
            if not isinstance(got, (int, float)) or isinstance(got, bool) or not (lo <= got <= hi):
                bad.append(f"{k}: {got!r} (want a value in [{lo}, {hi}])")
        for k in case.get("must_be_measurable") or []:
            got = (obs.get("results") or {}).get(k)
            if got is None or str(got).startswith(("UNMEASURABLE", "ERROR")):
                bad.append(f"{k}: {got!r} (must be measurable)")
        return bad
    for k, v in (exp.get("flags") or {}).items():
        if (obs.get("flags") or {}).get(k) != v:
            bad.append(f"result flag {k} = {(obs.get('flags') or {}).get(k)} (want {v})")
    if "pass" in exp and obs.get("pass") != exp["pass"]:
        bad.append(f"verdict pass={obs.get('pass')} (want {exp['pass']})")
    if exp.get("joint_breaks_min") is not None and obs.get("joint_breaks", 0) < exp["joint_breaks_min"]:
        bad.append(f"joint_breaks {obs.get('joint_breaks')} < {exp['joint_breaks_min']}")
    got = {c["i"]: c for c in obs.get("checks") or []}
    for e in exp.get("checks") or []:
        c = got.get(e["i"])
        tag = f"check {e['i']} {e.get('measure')} {json.dumps(e.get('args'), default=str)[:80]}"
        if c is None:
            bad.append(f"{tag}: missing")
            continue
        if e.get("measurable", True) and not c["measurable"]:
            bad.append(f"{tag}: UNMEASURABLE ({(c.get('why') or '')[:120]})")
            continue
        for k, v in (e.get("detail_expect") or {}).items():
            if (c.get("detail") or {}).get(k) != v:
                bad.append(f"{tag}: detail.{k} = {(c.get('detail') or {}).get(k)!r} (want {v!r})")
        if "pass_by_feature" in e:
            for f, v in e["pass_by_feature"].items():
                if f in (case.get("_have") or ()):
                    e = {**e, "pass": v}
                    if v is None:
                        e = {k: x for k, x in e.items() if k != "value"} if c.get("pass") is None else e
        if e.get("volatile") is True or e.get("volatile") == "pass":
            continue  # run-to-run physics variation flips it (same toolkit): only measurability is compared
        if e.get("volatile") == "value":
            e = {k: v for k, v in e.items() if k != "value"}  # its value drifts run to run; its pass flag must hold
        if "pass" in e and c["pass"] != e["pass"]:
            bad.append(f"{tag}: pass {c['pass']} (want {e['pass']}; value {c['value']})")
        if "value" in e and e["value"] is not None and c["measurable"]:
            v, w = c["value"], e["value"]
            if isinstance(w, str) or isinstance(v, str) or isinstance(w, bool):
                if v != w:
                    bad.append(f"{tag}: value {v!r} (want {w!r})")
            elif abs(float(v) - float(w)) > tol_of(e):
                bad.append(f"{tag}: value {v} (want {w} +- {tol_of(e):.4g})")
    return bad


def record(case: dict, obs: dict) -> dict:
    """Golden expectations from an observation; pinned hand-set fields win."""
    exp = dict(case.get("expect") or {})
    if case["kind"] == "static" or (case["kind"] == "script" and case.get("result_fields")):
        res = dict(obs.get("results") or {})
        for k in exp.get("pinned_keys") or []:
            if res.get(k) != (exp.get("results") or {}).get(k):
                print("RECORD-PIN-MISMATCH", case["id"], k, res.get(k), "pinned", (exp.get("results") or {}).get(k))
            res[k] = (exp.get("results") or {}).get(k)
        exp["results"] = res
        return exp
    if not exp.get("pinned_pass"):
        exp["pass"] = obs.get("pass")
    if obs.get("joint_breaks"):
        exp["joint_breaks_min"] = obs["joint_breaks"]
    pinned = {e["i"]: e for e in exp.get("checks") or [] if e.get("pinned")}
    volatile = {e["i"] for e in exp.get("checks") or [] if e.get("volatile")}
    checks = []
    for c in obs.get("checks") or []:
        e = {"i": c["i"], "measure": c["measure"], "args": c["args"], "value": c["value"], "pass": c["pass"],
             "measurable": c["measurable"]}
        if c["i"] in pinned:
            e = {**e, **pinned[c["i"]]}
        if c["i"] in volatile:
            e["volatile"] = True
        for pc in case.get("pin_checks") or []:
            if c["measure"] == pc["measure"] and (c["args"] or {}).get("a") == pc["a"] and (pc.get("b") is None or (c["args"] or {}).get("b") == pc["b"]):
                e.update({k: pc[k] for k in ("pass", "measurable", "value") if k in pc}, pinned=True)
        if c["measure"] in (case.get("pin_measure_pass") or {}):
            e.update({"pass": case["pin_measure_pass"][c["measure"]], "pinned": True})
        for pd in case.get("pin_detail") or []:
            if c["measure"] == pd["measure"] and str((c["args"] or {}).get("a", "")).startswith(pd["a_prefix"]):
                e["detail_expect"] = pd["detail"]
                e["pinned"] = True
        if "pin_stamped" in case and "stamped" in (c["args"] or {}):
            e.update({"pass": case["pin_stamped"], "pinned": True})
        checks.append(e)
    exp["checks"] = checks
    return exp


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--toolkit", required=True)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--record", action="store_true")
    ap.add_argument("--upload", action="store_true")
    a = ap.parse_args(argv)
    tk = Path(a.toolkit).expanduser().resolve()
    cases = json.loads((HERE / "cases.json").read_text())
    want = set(filter(None, a.only.split(",")))
    src = (tk / "doab_eval.py").read_text()
    have = {f for f, mark in FEATURES.items() if mark in src}
    rt_src = (tk / "level2" / "mech_runtime.py") if (tk / "level2" / "mech_runtime.py").exists() else \
        Path(os.path.expanduser("~/rss/isaac_doab/level2/mech_runtime.py"))
    rt_text = rt_src.read_text() if rt_src.exists() else ""
    have |= {f for f, mark in RT_FEATURES.items() if mark in rt_text}
    ti_text = (tk / "twin_info.py").read_text() if (tk / "twin_info.py").exists() else ""
    have |= {f for f, mark in {"ti_remap": "def _remap_foreign_assets("}.items() if mark in ti_text}
    l1_text = (tk / "level1.py").read_text() if (tk / "level1.py").exists() else ""
    have |= {f for f, mark in LEVEL1_FEATURES.items() if mark in l1_text}
    skipped = [c["id"] for c in cases if set((c.get("requires") or []) + (c.get("requires_rt") or [])) - have]
    todo = [c for c in cases if (not want or c["id"] in want) and c["id"] not in skipped]
    md5 = md5_8(tk / "doab_eval.py")
    files = {f: md5_8(tk / f) for f in ("doab_eval.py", "level1.py", "twin_info.py", "measure_start.py",
                                        "level2/mech_runtime.py") if (tk / f).exists()}
    for c in todo:
        c["_have"] = sorted(have)
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        obs = dict(zip([c["id"] for c in todo], ex.map(lambda c: observe(tk, c), todo)))
    if a.record:
        for c in cases:
            if c["id"] in obs and "error" not in obs[c["id"]]:
                c["expect"] = record(c, obs[c["id"]])
                c["recorded_with"] = md5
        tmp = HERE / ".cases.json.tmp"
        for c in cases:
            c.pop("_have", None)
        tmp.write_text(json.dumps(cases, indent=1, default=str))
        tmp.replace(HERE / "cases.json")
    report = {"md5": md5, "files": files, "n_cases": len(todo), "suite_cases": len(cases),
              "ran_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "cases": {}, "failed": [], "skipped_feature_absent": skipped}
    for c in todo:
        o = obs[c["id"]]
        probs = compare(c, o) if not a.record else (["crash: " + o["error"]] if "error" in o else [])
        report["cases"][c["id"]] = {"pass": not probs, "problems": probs, "seconds": o.get("seconds"),
                                    "joint_breaks": o.get("joint_breaks"), "twin_info": o.get("twin_info"),
                                    "covers": c.get("covers")}
        if probs and c.get("quarantined"):
            report.setdefault("quarantined_failures", []).append({"id": c["id"], "why": c["quarantined"], "problems": probs[:3]})
        elif probs:
            report["failed"].append(c["id"])
    report["pass"] = not report["failed"] and not want and len(todo) >= 20 and not a.record
    out = HERE / "results" / f"{md5}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, indent=1))
    for cid, r in report["cases"].items():
        print("CASE", "PASS" if r["pass"] else "FAIL", cid, f"{r['seconds']} s", f"twin_info={r['twin_info']}" if r.get("twin_info") else "",
              f"n_problems={len(r['problems'])}" if r["problems"] else "", "; ".join(r["problems"]))  # every failing check (was cut at 400 chars)
    print("SUITE", "PASS" if report["pass"] else "FAIL", md5, f"n_cases={len(todo)}", f"failed={report['failed']}")
    if a.upload and report["pass"]:
        # one report per toolkit file's md5 (the gate looks up the md5 of the file being deployed)
        for f, m in files.items():
            rep = {**report, "md5": m, "file": f}
            p = out.parent / f"{m}.json"
            p.write_text(json.dumps(rep, indent=1))
            subprocess.run(["gcloud", "storage", "cp", "-q", str(p), f"{GS}/{m}.json"], check=True)
            print("UPLOADED", f, f"{GS}/{m}.json")
    return 0 if report["pass"] or a.record else 1


if __name__ == "__main__":
    sys.exit(main())
