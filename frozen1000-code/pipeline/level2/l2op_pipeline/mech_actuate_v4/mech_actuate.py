#!/usr/bin/env python3
"""Layer-1 L2 mechanism actuation test driver (l2op, 2026-11-17).
usage: mech_actuate.py <sid> --work DIR [--only n1,n2] [--states start,goal] [--repeats 3] [--mech-sim 240] [--mech-wall 1200]
budget is PER MECHANISM (not per scene): a mechanism that uses more than --mech-sim sim s or --mech-wall wall s is stopped
(verdict NOT_RUN, timeout) and the next one starts; each level2.py run gets 600 s + n_mechanisms x the mechanism budget
(--max-seconds / --max-wall only cap that if given). Timed-out repeats are not voted; counts say 'timeout k'.
repeats: every state is run N independent times (separate level2.py processes, default 3); per mechanism and state the
verdict is the MAJORITY of the judged repeats (tie -> the more severe: BREAKS > DOESNT_HOLD > NO_CHANGE >
NOT_ACTUATABLE > WORKS), with counts ('BREAKS 2/3, WORKS 1/3') and MARGINAL when the judged repeats disagree.
states: start = the bundle's initial state; goal = the scene's Level 1 goal.json applied as --start-state
(every operation done: screws seated, clamps closed ...). One level2.py run per state.
Tests exactly the RELEASED scene (mact_source.py: kit release film_reexport/out or to_gcp, only when its
scene.usda md5 == the NAS release md5; source + md5s recorded in out/source.json and mech_actuate.json), runs level2.py with mech_actuate_routine.py
(direct-wrench column), writes DIR/out/mech_actuate.json and DIR/out/verdicts.txt (one line per mechanism)."""
import argparse, json, os, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
RSS = Path.home() / "rss"
B = "gs://rss-frozen1000-sync"
ap = argparse.ArgumentParser()
ap.add_argument("sid"); ap.add_argument("--work", required=True); ap.add_argument("--only", default="")
ap.add_argument("--max-seconds", type=float, default=None); ap.add_argument("--max-wall", type=float, default=None)
ap.add_argument("--mech-sim", type=float, default=240.0, help="sim s budget per mechanism")
ap.add_argument("--mech-wall", type=float, default=1200.0, help="wall s budget per mechanism")
ap.add_argument("--routine", default=str(HERE / "mech_actuate_routine.py"))
ap.add_argument("--level2", default=None, help="harness (default toolkit level2/level2.py); triage: level2_bag.py (+ --pre-attach)")
ap.add_argument("--pre-attach", default=None, help="triage SCENE variant hook (needs --level2 level2_bag.py)")
ap.add_argument("--states", default="start,goal")
ap.add_argument("--repeats", type=int, default=3, help="independent level2.py runs per state (majority verdict)")
ap.add_argument("--release-md5", default=None, help="NAS released scene.usda md5 (else release index)")
ap.add_argument("--release-index", default=None, help="TSV sid<TAB>released scene.usda md5 (local or gs); env MACT_RELEASE_INDEX")
ap.add_argument("--record-camera", default=None, help="clip: level2 --record --camera NAME (e.g. mact_clip from triage_pre.py variant clip); take.mp4 per run dir")
ap.add_argument("--allow-unverified", action="store_true", help="test without a NAS md5 (recorded verified=false)")
a = ap.parse_args()
W = Path(a.work); src, out = W / "src", W / "out"
out.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(HERE))
import mact_source
SRC, why = mact_source.resolve(a.sid, W, a.release_md5, a.release_index, a.allow_unverified)
if SRC is None:
    (out / "source.json").write_text(json.dumps({"sid": a.sid, "refused": why}, indent=1))
    sys.exit(f"{'FAILED' if why.startswith('FAILED') else 'REFUSED'}: {a.sid}: {why}")
print(f"source {SRC['kind']} usda {SRC['scene_usda_md5']} verified {SRC['verified']} ({SRC['reason']})")
tw = W / "twin"
if not tw.exists():
    shutil.copytree(src / "twin", tw, symlinks=True, ignore=shutil.ignore_patterns("doability", "run", "*.mp4"))
(tw / "run").mkdir(exist_ok=True)
goal = W / "level1_goal.json"   # fetched by mact_source from the same release (kit: VERIFY fr_l1_goal)
man = json.loads((src / "isaac" / "manifest.json").read_text())
env = dict(os.environ, OMNI_KIT_ACCEPT_EULA="YES", MACT_ONLY=a.only,
           MACT_MECH_SIM_S=str(a.mech_sim), MACT_MECH_WALL_S=str(a.mech_wall))
TESTED = {"snap", "plug", "seal", "join", "screw", "button", "switch", "stick"}   # types the routine actuates (others: instant NOT_ACTUATABLE)
NM = max(1, len([d for d in man.get("mechanisms") or [] if (not a.only or d.get("name") in a.only.split(","))
                 and (d.get("type") in TESTED or ((d.get("params") or {}).get("soft") or {}).get("attachment"))]))
MAXS = 60 + NM * a.mech_sim if a.max_seconds is None else a.max_seconds
MAXW = 600 + NM * a.mech_wall if a.max_wall is None else a.max_wall
print(f"budget per mechanism: sim {a.mech_sim:.0f} s, wall {a.mech_wall:.0f} s; {NM} actuated mechanisms -> per level2 run "
      f"max-seconds {MAXS:.0f}, max-wall {MAXW:.0f}", flush=True)
from mact_vote import majority
R = max(1, a.repeats)
allres, lines, rcs = {}, [], {}
for st in [x for x in a.states.split(",") if x]:
    for k in range(1, R + 1):
        tag = st if k == 1 else f"{st}_r{k}"        # repeat 1 keeps the old paths (out/, out/goal/)
        o = out if tag == "start" else out / tag
        o.mkdir(parents=True, exist_ok=True)
        j = o / "mech_actuate.json"
        j.unlink(missing_ok=True)
        if st == "goal" and not goal.exists():
            rc, res = "no_goal", {"mechanisms": {}, "error": "no Level 1 goal.json in the bucket"}
        else:
            cmd = [RSS / "isaac" / "bin" / "python", Path(a.level2) if a.level2 else RSS / "isaac_doab" / "level2" / "level2.py", "--bundle", src / "isaac",
                   "--twin", tw, "--routine", a.routine, "--out", o, "--no-checks", "--grippers", "1",
                   "--max-seconds", MAXS, "--max-wall", MAXW, "--settle", "0.5",
                   "--no-finger-monitor", "--palm-check-every", "0"] + (["--start-state", goal] if st == "goal" else []) + (["--pre-attach", a.pre_attach] if a.pre_attach else []) + (["--record", "--camera", a.record_camera] if a.record_camera else [])
            with open(out / ("level2.log" if tag == "start" else f"level2_{tag}.log"), "w") as f:
                try:
                    rc = subprocess.run([str(c) for c in cmd], stdout=f, stderr=subprocess.STDOUT, env=env,
                                        timeout=MAXW + 600).returncode
                except subprocess.TimeoutExpired:
                    rc = "timeout"
            res = json.loads(j.read_text()) if j.exists() else {"mechanisms": {}}
        rcs[tag] = rc
        allres[tag] = res
        print(f"state {st} repeat {k}/{R} rc {rc} judged {len(res.get('mechanisms') or {})}", flush=True)
        if rc == "no_goal":
            break
    for d in man.get("mechanisms") or []:
        n = d.get("name")
        if a.only and n not in a.only.split(","):
            continue
        reps = [allres[st if k == 1 else f"{st}_r{k}"]["mechanisms"].get(n) for k in range(1, R + 1)
                if (st if k == 1 else f"{st}_r{k}") in allres]
        judged = [r for r in reps if r and r.get("verdict") != "NOT_RUN"]
        tmo = [r for r in reps if r and r.get("timeout")]
        if not judged:
            why = (tmo[0].get("why") if tmo else f"rc={rcs.get(st)} (crash/scene wall/no goal before this mechanism)")
            lines.append(f"{a.sid}\t{n}\t{d.get('type')}\t{st}\tNOT_RUN\treps=0/{R}" + (f" (timeout {len(tmo)})" if tmo else "")
                         + f"\t-\treverses=None\t{why}")
            continue
        v, cnt, marg = majority([r["verdict"] for r in judged])
        r0 = next(r for r in judged if r["verdict"] == v)     # first repeat that gave the majority verdict
        cnt += (f" (not run {R - len(judged)}" + (f", timeout {len(tmo)}" if tmo else "") + ")") if len(judged) < R else ""
        lines.append(f"{a.sid}\t{n}\t{d.get('type')}\t{st}\t{v}\treps={cnt}\t{'MARGINAL' if marg else 'stable'}"
                     f"\treverses={r0.get('reverses')}\t{r0.get('why', '')}")
(out / "verdicts.txt").write_text("\n".join(lines) + "\n")
(out / "mech_actuate.json").write_text(json.dumps({"sid": a.sid, "source": SRC, "repeats": R, "level2_rc": rcs, "states": allres}, indent=1, default=str))
print("\n".join(lines))
print("rc", rcs)
(out / "source.json").write_text(json.dumps(SRC, indent=1))
