#!/usr/bin/env python3
"""object-level check (2) ROBUSTNESS driver (l2op s537, coordinator 2026-11-20T06:11Z).
usage: robust.py <sid> --work DIR [--trials b0,n1,...,n8,s1,s2] [--max-wall 1500]
Tests exactly the RELEASED scene + its released Level 1 goal (mact_source.py rule, md5-verified; recorded in source.json).
One level2.py run per trial (checks ON, --start-state = the goal, robust_routine.py): b0 = control (settle only),
n<k> = nudge every rigid task object 2-5 mm / 2-5 deg (seed k), s<k> = 0.5 m/s^2 table shake 0.5 s (seed k).
Trial passes when level2.py's own end-of-run judgement passes every SCORED L1 check (pass not None) and the sim is
finite; history checks that a static goal cannot show (start_trivial / deferred, pass None) are listed as unscored.
Writes DIR/out/robust_summary.json + DIR/out/verdict.txt:
  verdict GOAL_FAILS_L1 (control fails) | ROBUST (>= 0.9 of perturbations pass) | KNIFE_EDGE (< 0.7) | SENSITIVE (between)
  | NO_TASK_OBJECTS (nothing rigid to nudge; shake only) | NOT_RUN."""
import argparse, json, os, shutil, subprocess, sys
from collections import Counter
from pathlib import Path
HERE = Path(__file__).resolve().parent
RSS = Path.home() / "rss"
ap = argparse.ArgumentParser()
ap.add_argument("sid"); ap.add_argument("--work", required=True)
ap.add_argument("--trials", default="b0,s1,n1,n2,n3,s2,n4,n5,n6,n7,n8")   # s1349: shakes early so early stop never skips them
ap.add_argument("--no-precision", action="store_true", help="skip the recorded precision run p0")
ap.add_argument("--no-early-stop", action="store_true", help="run all trials (default: stop once the 80%% rule is decided)")
ap.add_argument("--task", choices=("v3", "released"), default="v3", help="v2 (s1346): score the v3 CORE checks (scratch/rewrite_v3)")
ap.add_argument("--soft-trials", default="d1,d2,d3,d4", help="v2: soft-body nudges, run instead of n<k> when no rigid task object")
ap.add_argument("--max-wall", type=float, default=1500.0, help="wall s per level2.py run")
ap.add_argument("--routine", default=str(HERE / "robust_routine.py"))
ap.add_argument("--release-md5", default=None); ap.add_argument("--release-index", default=None)
ap.add_argument("--goal-dir", default=None, help="pack tool: test this local goal dir (goal.json + its npy files) instead of the bucket goal")
a = ap.parse_args()
W = Path(a.work); src, out = W / "src", W / "out"
out.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(HERE))
import mact_source
SRC, why = mact_source.resolve(a.sid, W, a.release_md5, a.release_index, False)
if SRC is None:
    (out / "source.json").write_text(json.dumps({"sid": a.sid, "refused": why}, indent=1))
    sys.exit(f"{'FAILED' if why.startswith('FAILED') else 'REFUSED'}: {a.sid}: {why}")
(out / "source.json").write_text(json.dumps(SRC, indent=1, default=str))
print(f"source {SRC['kind']} usda {SRC['scene_usda_md5']} verified {SRC['verified']} ({SRC['reason']})", flush=True)
goal = W / "level1_goal.json"
# v2 (s1346): v3 CORE task + v3 goal (rewrite_v3/goals/<sid>/goal.json) when present
import v3task
V3I = None
if a.task == "v3":
    V3I = v3task.load(a.sid, W)
    if V3I is None:
        (out / "verdict.txt").write_text(f"{a.sid}\tNOT_RUN\tno v3 task.json\n"); sys.exit("NOT_RUN: no v3 task")
    SRC.update(task="v3", task_url=V3I["url"], task_md5=V3I["md5"], v3_flags=V3I["flags"], v3_scored=V3I["n_scored"])
    if a.goal_dir:   # pack tool: the packed goal made in this job (files copied next to the work-dir goal)
        for _f in Path(a.goal_dir).iterdir():
            if _f.is_file():
                shutil.copy(_f, W / (_f.name if _f.name != "goal.json" else "pack_goal.json"))
        goal = W / "pack_goal.json"; SRC["goal_url"] = None; SRC["goal_from"] = f"pack goal dir {a.goal_dir}"
        SRC["goal_md5"] = __import__("hashlib").md5(goal.read_bytes()).hexdigest()
    elif V3I["goal_url"]:
        SRC["goal_url"] = V3I["goal_url"]; SRC["goal_from"] = "v3_goal"; goal = W / "v3_goal.json"
        v3task._get(V3I["goal_url"], goal)
    (out / "source.json").write_text(json.dumps(SRC, indent=1, default=str))
    if not V3I["n_scored"]:
        (out / "verdict.txt").write_text(f"{a.sid}\tLEVEL2_ONLY\tno measurable v3 CORE check ({V3I['flags']})\n"); sys.exit(0)
# s1364 (inbox 23:36Z): no v3 goal and no goal in the release source (older kit releases: VERIFY.json without
# fr_l1_goal) -> (1) rewrite_v3/goal_map_v3.tsv row (md5-checked), else (2) the scene's Level 1 goal
# from_gcp/doability_level1/<sid>/doability/goal.json (same rule as fgrip.py v5 / bag_job.sh v2.4). Recorded in goal_from.
if not goal.exists() and not SRC.get("goal_url"):
    import hashlib
    B = "gs://rss-frozen1000-sync"; gm = W / "goal_map_v3.tsv"; row = None
    if v3task._get(f"{B}/scratch/rewrite_v3/goal_map_v3.tsv", gm):
        for ln in gm.read_text().splitlines():
            p = ln.split("\t")
            if p and p[0] == a.sid and len(p) > 2 and "/" in p[1]:
                row = p
    if row:
        gf = W / "map_goal.json"
        if v3task._get(f"{B}/{row[1]}", gf):
            m = hashlib.md5(gf.read_bytes()).hexdigest()
            if row[2] and m != row[2]:
                (out / "verdict.txt").write_text(f"{a.sid}\tNOT_RUN\tgoal_map_v3 goal md5 {m} != map {row[2]}\n"); sys.exit("NOT_RUN: goal md5")
            goal = gf
            SRC.update(goal_url=f"{B}/{row[1]}", goal_md5=m, goal_from="goal_map_v3", goal_map_bundle_md5=row[3] if len(row) > 3 else None,
                       goal_map_note=row[4] if len(row) > 4 else None,
                       goal_map_bundle_match=(len(row) > 3 and row[3] == SRC.get("scene_usda_md5")))
    if not goal.exists():
        gu = f"{B}/from_gcp/doability_level1/{a.sid}/doability/goal.json"; gf = W / "fallback_goal.json"
        if v3task._get(gu, gf):
            goal = gf
            SRC.update(goal_url=gu, goal_md5=hashlib.md5(gf.read_bytes()).hexdigest(), goal_from="from_gcp_level1_fallback")
    (out / "source.json").write_text(json.dumps(SRC, indent=1, default=str))
if not goal.exists():
    (out / "verdict.txt").write_text(f"{a.sid}\tNOT_RUN\tno released Level 1 goal.json\n"); sys.exit("NOT_RUN: no goal")
# goal film files (deformable_points) next to the goal, as in bag_job.sh
g = json.loads(goal.read_text())
for v in (g.get("deformable_points") or {}).values():
    f = v.get("file") if isinstance(v, dict) else None
    if f and SRC.get("goal_url") and not (W / f).exists():
        (W / f).parent.mkdir(parents=True, exist_ok=True)
        url = SRC["goal_url"].rsplit("/", 1)[0] + "/" + f
        for cmd in (["gcloud", "storage", "cp", url, str(W / f)], ["gsutil", "-q", "cp", url, str(W / f)]):  # gsutil fallback (s16: gcloud cp failed silently)
            r = subprocess.run(cmd, capture_output=True, text=True)
            if (W / f).exists(): break
            print(f"goal film {f}: {cmd[0]} rc {r.returncode}: {(r.stderr or '').strip()[-300:]}", flush=True)
        print(f"goal film {f}: {'ok' if (W / f).exists() else 'NOT FETCHED'}", flush=True)
# film paths in the goal are relative: level1.apply_goal resolves them against goal["_dir"] (else the cwd) -> pin it
miss = [v.get("file") for v in (g.get("deformable_points") or {}).values() if isinstance(v, dict) and v.get("file") and not (W / v["file"]).exists()]
if miss:
    (out / "verdict.txt").write_text(f"{a.sid}\tNOT_RUN\tgoal film not fetched: {miss}\n"); sys.exit(f"FAILED: goal film not fetched {miss}")
g["_dir"] = str(W)
goal = W / "level1_goal_dir.json"
goal.write_text(json.dumps(g))
tw = W / "twin"
(src / "twin").mkdir(parents=True, exist_ok=True)   # s1347: eval_* flat package has no twin dir (the v3 task is installed below)
if not tw.exists():
    shutil.copytree(src / "twin", tw, symlinks=True, ignore=shutil.ignore_patterns("doability", "run", "*.mp4"))
if V3I:
    v3task.install(tw, V3I)
(tw / "run").mkdir(exist_ok=True)
TWA = v3task.bundle_args(a.sid, W, tw, SRC)   # s1347: eval_* -> --task/--info (Isaac-native eval mode)
L2 = RSS / "isaac_doab" / "level2" / "level2.py"
rows = []


def soft_goal(tr):
    """v2: d<k> = the goal with every deformable's points (deformable_points + its pose if posed) shifted 2-5 mm in a
    random direction (no downward component), seed k; settle-only routine. -> path of the perturbed goal."""
    import numpy as np
    rng = np.random.default_rng(1000 + int(tr[1:] or 0)); gd = json.loads(goal.read_text()); info = {}
    for nm, sp in (gd.get("deformable_points") or {}).items():
        if not isinstance(sp, dict):
            continue
        u = rng.normal(size=3); u[2] = abs(u[2]); u /= np.linalg.norm(u); d = float(rng.uniform(0.002, 0.005))
        if sp.get("file"):
            f = Path(sp["file"]); f = f if f.is_absolute() else W / f
            P = np.load(f) if f.suffix == ".npy" else np.asarray(json.loads(f.read_text()), float)
            nf = W / f"{tr}_{f.stem}.npy"; np.save(nf, P + u * d); sp["file"] = nf.name
        elif sp.get("points") is not None:
            sp["points"] = (np.asarray(sp["points"], float) + u * d).tolist()
        else:
            continue
        ps = (gd.get("poses") or {}).get(nm)
        if isinstance(ps, list) and len(ps) >= 3:
            gd["poses"][nm] = [ps[0] + u[0] * d, ps[1] + u[1] * d, ps[2] + u[2] * d] + list(ps[3:])
        info[nm] = {"d_mm": round(d * 1000, 2), "dir": [round(float(x), 3) for x in u]}
    gd["_dir"] = str(W); gd["_soft_nudge"] = info
    gp = W / f"goal_{tr}.json"; gp.write_text(json.dumps(gd)); return gp, info


# v3 (s1347, coordinator 2026-11-28T19:45Z): the robustness part IS the Level 1 evidence for the v3 task.
# L1 control = the live grader level1.py on the untouched goal (full level1_result.json kept, grader md5s recorded);
# Level 1 pass = control passes AND >= 80% of the perturbation trials hold.
import hashlib
_md5 = lambda f: hashlib.md5(Path(f).read_bytes()).hexdigest() if Path(f).exists() else None
L1P = RSS / "isaac_doab" / "level1.py"
GRADER = {"level1.py": _md5(L1P), "doab_eval.py": _md5(RSS / "isaac_doab" / "doab_eval.py"), "level2.py": _md5(L2),
          "task.json": _md5(tw / "task.json"), "goal": _md5(goal)}
l1o = out / "l1_control"; shutil.rmtree(l1o, ignore_errors=True); l1o.mkdir(parents=True)
cmd = [RSS / "isaac" / "bin" / "python", L1P, "--bundle", src / "isaac", *TWA, "--goal", goal, "--out", l1o]
with open(out / "level1_control.log", "w") as f:
    try:
        l1rc = subprocess.run([str(c) for c in cmd], stdout=f, stderr=subprocess.STDOUT, env=dict(os.environ, OMNI_KIT_ACCEPT_EULA="YES"), timeout=1800).returncode
    except subprocess.TimeoutExpired:
        l1rc = "timeout"
L1R = json.loads((l1o / "level1_result.json").read_text()) if (l1o / "level1_result.json").exists() else None
L1C = {"rc": l1rc, "pass": (L1R or {}).get("pass"), "checks_pass": (L1R or {}).get("checks_pass"), "stable": (L1R or {}).get("stable"),
       "grader_md5": GRADER, "result": "l1_control/level1_result.json" if L1R else None,
       "margins": v3task.margins((L1R or {}).get("checks"))}
(l1o / "grader_md5.json").write_text(json.dumps(L1C, indent=1, default=str))
print(f"L1 control (level1.py {str(GRADER['level1.py'])[:8]}) rc {l1rc} pass {L1C['pass']}", flush=True)
TR = [x for x in a.trials.split(",") if x]
# s1349 EARLY STOP (coordinator 20:11Z): N = planned perturbation trials, need = ceil(0.8 N). Stop as soon as
# passes >= need (final frac >= need/N >= 0.8 whatever the rest do) or fails > N - need (can no longer reach 80%).
# Identical L1 decision to running all N (not-judged trials only shrink the denominator, which keeps both bounds).
def run_trial(tr, tgoal):
    o = out / tr; shutil.rmtree(o, ignore_errors=True); o.mkdir(parents=True)
    env = dict(os.environ, OMNI_KIT_ACCEPT_EULA="YES", ROB_TRIAL=tr)
    cmd = [RSS / "isaac" / "bin" / "python", L2, "--bundle", src / "isaac", *TWA, "--routine", a.routine,
           "--out", o, "--grippers", "1", "--settle", "0.5", "--max-seconds", "30", "--max-wall", a.max_wall,
           "--no-finger-monitor", "--palm-check-every", "0", "--start-state", tgoal]
    with open(out / f"level2_{tr}.log", "w") as f:
        try:
            rc = subprocess.run([str(c) for c in cmd], stdout=f, stderr=subprocess.STDOUT, env=env, timeout=a.max_wall + 600).returncode
        except subprocess.TimeoutExpired:
            rc = "timeout"
    res = json.loads((o / "level2_result.json").read_text()) if (o / "level2_result.json").exists() else {}
    rj = json.loads((o / "robust.json").read_text()) if (o / "robust.json").exists() else {}
    return rc, res, rj

def _trial_body(tr, rc, res, rj, snudge):
    global TR
    # history checks (observer/maxhist: met before the routine = start_trivial, deferred) cannot be judged from a
    # static goal state -> pass None = UNSCORED (reported, never counted as pass or fail)
    scored = [c for c in res.get("checks") or [] if c.get("pass") is not None]
    unscored = [f"{c['check'].get('measure')}" for c in res.get("checks") or [] if c.get("pass") is None]
    ok = (bool(scored) and all(c["pass"] is True for c in scored) and res.get("finite") is not False) if res.get("checks") else None
    if not rj:   # s1347: the routine crashed (no robust.json) -> the perturbation was never applied: not judged
        ok = None
    fails = [f"{c['check'].get('measure')}({','.join(str(x) for x in (c['check'].get('args') or {}).values())[:60]})"
             for c in scored if c.get("pass") is not True]
    row = {"trial": tr, "rc": rc, "judged": ok is not None, "pass": ok, "n_scored": len(scored), "unscored": unscored,
           "checks_pass": res.get("checks_pass"), "finite": res.get("finite"), "failing": fails,
           "baseline_pass": rj.get("baseline_pass"), "after_pass_instant": rj.get("after_pass"),
           "n_objects": len(rj.get("task_objects") or {}), "achieved": rj.get("nudge_achieved") or (rj.get("shake") or {}).get("during"),
           "settled": rj.get("after_settle_2s"), "error": rj.get("error"),
           "margins": v3task.margins(res.get("checks"))}
    if snudge is not None:
        row["n_objects"] = len(snudge); row["achieved"] = snudge
    rows.append(row)
    # v2: control has no rigid task object but the goal shapes deformables -> soft nudges instead of rigid nudges
    if tr == "b0" and row["n_objects"] == 0 and (json.loads(goal.read_text()).get("deformable_points") or {}):
        TR = TR[:k] + [x for x in a.soft_trials.split(",") if x] + [x for x in TR[k:] if x[0] != "n"]
        print(f"no rigid task object: soft nudges {a.soft_trials} replace the rigid nudges", flush=True)
    print(f"trial {tr} rc {rc} pass {row['pass']} baseline {row['baseline_pass']} failing {fails[:4]} {row['error'] or ''}", flush=True)

def ctl_pass_ok():
    c = next((r for r in rows if r["trial"] == "b0"), None)
    return bool(c and c["pass"] is True and c["n_objects"] > 0)

import math
early = None
k = 0
while k < len(TR):
    _pl = [x for x in TR if x[0] in "nsd"]; _N = len(_pl); _need = math.ceil(0.8 * _N)
    _pt = [r for r in rows if r["trial"][0] in "nsd" and r["judged"]]
    _P = sum(r["pass"] is True for r in _pt); _F = sum(r["pass"] is not True for r in _pt)
    if not a.no_early_stop and _N and rows and (_P >= _need or _F > _N - _need):
        early = {"stopped_after": [r["trial"] for r in rows], "skipped": TR[k:], "planned_n": _N, "need": _need,
                 "passes": _P, "fails": _F, "decided": "PASS" if _P >= _need else "FAIL"}
        print(f"early stop: {early['decided']} after {_P} pass / {_F} fail of {_N} planned (need {_need}); skipped {TR[k:]}", flush=True)
        break
    tr = TR[k]; k += 1
    tgoal, snudge = (soft_goal(tr) if tr[0] == "d" else (goal, None))
    rc, res, rj = run_trial(tr, tgoal)
    _trial_body(tr, rc, res, rj, snudge)

# s1350 PRECISION (coordinator 20:19Z; RECORDED, never gating): one extra run p0 from the same goal. Each rigid task
# object is set (PhysX pose write, no physics step) to its settled goal pose shifted 2/5/10/20 mm (+-x, +-y, +z) or
# 2/5/10/20 deg (+-z, +x, +y axes), the checks are read at that pose, the pose restored -> largest offset per direction
# that keeps every check that passed at the settled goal passing.
PREC = None
if not a.no_precision and ctl_pass_ok():
    rc, res, rj = run_trial("p0", goal)
    PREC = (rj.get("precision") if rj else None) or {"error": (rj or {}).get("error") or f"no robust.json (rc {rc})"}
    print(f"precision p0 rc {rc}: {json.dumps((PREC or {}).get('summary'))[:300]}", flush=True)
ctl = next((r for r in rows if r["trial"] == "b0"), None)
pert = [r for r in rows if r["trial"][0] in "nsd" and r["judged"]]   # S<k> = diagnostic, never counted
frac = (sum(r["pass"] is True for r in pert) / len(pert)) if pert else None
fr = lambda k: (lambda xs: (round(sum(r["pass"] is True for r in xs) / len(xs), 3), len(xs)) if xs else (None, 0))([r for r in pert if r["trial"][0] == k])
fc = Counter(f for r in pert for f in r["failing"])
if ctl is None or not ctl["judged"]:
    v = "NOT_RUN"
elif ctl["pass"] is not True:
    v = "GOAL_FAILS_L1"
elif not pert:
    v = "NOT_RUN"
elif max((r["n_objects"] for r in rows), default=0) == 0 and frac is not None and frac >= 0.9:
    v = "NO_TASK_OBJECTS"   # v2: soft-only scenes with deformable goal shapes get d<k> trials and a normal verdict
else:
    v = "ROBUST" if frac >= 0.9 else ("KNIFE_EDGE" if frac < 0.7 else "SENSITIVE")
l1_trials = (frac is not None and frac >= 0.8)
L1C["trials_frac"] = frac; L1C["trials_n"] = len(pert)
L1C["level1_pass"] = bool(L1C["pass"] is True and l1_trials)
L1C["rule"] = "level1.py control pass AND >= 80% of perturbation trials hold"
L1C["early_stop"] = early
if early and early["skipped"] and v in ("ROBUST", "SENSITIVE", "KNIFE_EDGE"):
    v += "_EARLY"   # band from the trials run; skipped trials could move ROBUST/SENSITIVE/KNIFE_EDGE across a band edge (L1 pass/fail is exact)
S = {"sid": a.sid, "verdict": v, "level1": L1C, "pass_frac": frac, "nudge": fr("n"), "soft_nudge": fr("d"), "shake": fr("s"), "task": "v3" if V3I else "released", "control": ctl,
     "failing_checks": dict(fc.most_common()), "trials": rows, "early_stop": early,
     "margin_control": L1C["margins"], "precision": PREC, "margin_min_trials": v3task.min_margins([r["margins"] for r in pert]), "source": SRC, "not_judged": [r["trial"] for r in rows if not r["judged"]]}
(out / "robust_summary.json").write_text(json.dumps(S, indent=1, default=str))
line = (f"{a.sid}\t{v}\tpass {frac if frac is None else round(frac, 3)} ({sum(r['pass'] is True for r in pert)}/{len(pert)})"
        f"\tnudge {S['nudge'][0]}/{S['nudge'][1]}\tshake {S['shake'][0]}/{S['shake'][1]}"
        f"\tL1 {'PASS' if L1C['level1_pass'] else 'FAIL'} (level1 control {L1C['pass']}, trials {frac if frac is None else round(frac, 3)})"
        f"\tcontrol {ctl and ctl['pass']} (scored {ctl and ctl['n_scored']}, unscored {ctl and len(ctl['unscored'])})\tnot_judged {S['not_judged']}\tearly {early and early['decided']} skipped {early and early['skipped']}\tfailing {dict(fc.most_common(4))}")
(out / "verdict.txt").write_text(line + "\n")
print(line)
