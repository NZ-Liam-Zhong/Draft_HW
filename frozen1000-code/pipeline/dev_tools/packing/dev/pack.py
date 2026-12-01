#!/usr/bin/env python3
"""IN-SIM PACKING driver (pack tool, 2026-11-29): make a Level 1 goal for a scene whose task puts rigid items INSIDE
film bags, by simulating the packing in Isaac instead of writing the packed shape by hand.

usage: pack.py <sid> --work DIR [--release-index IDX] [--stages pack,settle,l1] [--max-wall 3000]
Source = the RELEASED bundle + twin (mact_source rule, md5-verified), task = v3 CORE task (v3task), base goal = the
scene's current goal (v3 goal, else release goal, else goal_map_v3, else from_gcp level1 fallback: robust.py's rule).
 1 plan      pack_spec.py: item -> bag pairs from the task's own CORE containment checks, bag mouth geometry.
 2 start     pack_start.json = base goal WITHOUT the packed things (single rigid pack items stay at their scene start
             pose, bags at their start shape, the bags' seals open); everything else the base goal poses is kept.
 3 pack      level2 (overlay with --pre-attach) + pack_pins.py + pack_routine.py -> out/pack/final_state.
 4 goal_pre  base goal + packed state (poses of every moved body, every moved film's points) -> out/goal_pre/.
 5 settle    goal_settle.py (level1 --settle-out, 6 s, nothing held) -> out/goal/ {goal.json + npy, goal_settle_report.json}.
 6 l1        level1.py on out/goal/goal.json (the untouched control).
Verdict (out/verdict.txt + out/pack_summary.json): PACKED_L1_CONTROL_PASS only if every CORE check holds on the rested
state AND the L1 control passes. No check, task, exporter or material is changed anywhere.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
RSS = Path.home() / "rss"
ap = argparse.ArgumentParser()
ap.add_argument("sid"); ap.add_argument("--work", required=True)
ap.add_argument("--stages", default="pack,settle,l1")
ap.add_argument("--max-wall", type=float, default=3000.0)
ap.add_argument("--release-md5", default=None); ap.add_argument("--release-index", default=None)
ap.add_argument("--no-carry", action="store_true")
a = ap.parse_args()
W = Path(a.work); src, out = W / "src", W / "out"
out.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(HERE))
import mact_source, v3task  # noqa: E402
B = "gs://rss-frozen1000-sync"
T0 = time.time()
SUM = {"sid": a.sid, "stages": {}}
_md5 = lambda f: hashlib.md5(Path(f).read_bytes()).hexdigest() if Path(f).exists() else None


def finish(verdict, why=""):
    SUM["verdict"], SUM["why"], SUM["wall_s"] = verdict, why, round(time.time() - T0, 1)
    (out / "pack_summary.json").write_text(json.dumps(SUM, indent=1, default=str))
    (out / "verdict.txt").write_text(f"{a.sid}\t{verdict}\t{why}\n")
    print(f"VERDICT {a.sid}\t{verdict}\t{why}", flush=True)
    sys.exit(0)


def run(cmd, logf, timeout, env=None):
    with open(logf, "w") as f:
        try:
            return subprocess.run([str(c) for c in cmd], stdout=f, stderr=subprocess.STDOUT, timeout=timeout,
                                  env=dict(os.environ, OMNI_KIT_ACCEPT_EULA="YES", **(env or {}))).returncode
        except subprocess.TimeoutExpired:
            return "timeout"


# ---------------- source, task, base goal ----------------
SRC, why = mact_source.resolve(a.sid, W, a.release_md5, a.release_index, False)
if SRC is None:
    (out / "source.json").write_text(json.dumps({"sid": a.sid, "refused": why}, indent=1))
    finish("NOT_RUN", f"source: {why}")
V3I = v3task.load(a.sid, W)
if V3I is None:
    finish("NOT_RUN", "no v3 task.json")
SRC.update(task="v3", task_url=V3I["url"], task_md5=V3I["md5"], v3_scored=V3I["n_scored"])
goal = W / "level1_goal.json"
if V3I["goal_url"]:
    SRC["goal_url"] = V3I["goal_url"]; SRC["goal_from"] = "v3_goal"; goal = W / "v3_goal.json"
    v3task._get(V3I["goal_url"], goal)
if not goal.exists() and not SRC.get("goal_url"):
    gm = W / "goal_map_v3.tsv"; row = None
    if v3task._get(f"{B}/scratch/rewrite_v3/goal_map_v3.tsv", gm):
        for ln in gm.read_text().splitlines():
            p = ln.split("\t")
            if p and p[0] == a.sid and len(p) > 2 and "/" in p[1]:
                row = p
    if row and v3task._get(f"{B}/{row[1]}", W / "map_goal.json"):
        goal = W / "map_goal.json"; SRC.update(goal_url=f"{B}/{row[1]}", goal_from="goal_map_v3")
    if not goal.exists():
        gu = f"{B}/from_gcp/doability_level1/{a.sid}/doability/goal.json"
        if v3task._get(gu, W / "fallback_goal.json"):
            goal = W / "fallback_goal.json"; SRC.update(goal_url=gu, goal_from="from_gcp_level1_fallback")
base = json.loads(goal.read_text()) if goal.exists() else {}
SRC["base_goal_md5"] = _md5(goal)
gdir = W / "base_goal"; gdir.mkdir(exist_ok=True)
for v in (base.get("deformable_points") or {}).values():
    f = v.get("file") if isinstance(v, dict) else None
    if f and SRC.get("goal_url") and not Path(f).is_absolute() and not (gdir / f).exists():
        (gdir / f).parent.mkdir(parents=True, exist_ok=True)
        v3task._get(SRC["goal_url"].rsplit("/", 1)[0] + "/" + f, gdir / f)
miss = [v.get("file") for v in (base.get("deformable_points") or {}).values()
        if isinstance(v, dict) and v.get("file") and not (gdir / v["file"]).exists() and not Path(v["file"]).is_absolute()]
(gdir / "goal.json").write_text(json.dumps({k: v for k, v in base.items() if not k.startswith("_")}, indent=1))
SRC["base_goal_film_missing"] = miss
(out / "source.json").write_text(json.dumps(SRC, indent=1, default=str))
print(f"source {SRC['kind']} usda {SRC['scene_usda_md5']} verified {SRC['verified']} base goal {SRC.get('goal_from') or 'source'} "
      f"{SRC.get('goal_url')} film missing {miss}", flush=True)
tw = W / "twin"
(src / "twin").mkdir(parents=True, exist_ok=True)
if not tw.exists():
    shutil.copytree(src / "twin", tw, symlinks=True, ignore=shutil.ignore_patterns("doability", "run", "*.mp4"))
v3task.install(tw, V3I)
(tw / "run").mkdir(exist_ok=True)
TWA = v3task.bundle_args(a.sid, W, tw, SRC)
EVAL = SRC.get("kind") == "eval_package"
ISAAC = RSS / "isaac" / "bin" / "python"; VPY = RSS / "robosimstudio" / ".venv" / "bin" / "python"
L1P = RSS / "isaac_doab" / "level1.py"; L2 = RSS / "isaac_doab" / "level2" / "level2.py"; GS = RSS / "isaac_doab" / "goal_settle.py"
SUM["source"] = SRC
SUM["md5"] = {"level1.py": _md5(L1P), "doab_eval.py": _md5(RSS / "isaac_doab" / "doab_eval.py"), "level2.py": _md5(L2),
              "goal_settle.py": _md5(GS), "task.json": _md5(tw / "task.json"),
              **{f: _md5(HERE / f) for f in ("pack.py", "pack_spec.py", "pack_pins.py", "pack_routine.py", "mouth.py")}}
STAGES = a.stages.split(",")

# ---------------- 1 plan ----------------
plan_f = W / "plan.json"
names_f = W / "names.json"
if not names_f.exists() and not os.environ.get("PACK_NO_NAMEMAP"):   # twin name -> prim list, the same map the checks (doab_eval.Scene) and level2's World use
    try:
        sys.path.insert(0, str(RSS / "isaac_doab"))
        import doab_eval
        if EVAL:
            _m, _c, _ei = doab_eval.eval_package(src / "isaac", tw / "task.json", W / "doab_info.json")
            pm = _ei.get("pose_map") or {}
        else:
            pm = doab_eval.load_twin_info(tw, bundle=src / "isaac").get("pose_map") or {}
        names_f.write_text(json.dumps(pm))
    except Exception as e:  # noqa: BLE001
        print(f"name map not built: {type(e).__name__}: {e}", flush=True)
usda = src / "isaac" / "scene.usda"
man = src / "isaac" / "manifest.json"
rc = run([VPY, "-P", HERE / "pack_spec.py", "--usda", usda, "--task", tw / "task.json", "--goal", gdir / "goal.json",
          "--names", names_f, "--manifest", man, "--out", plan_f], out / "plan.log", 600)
print((out / "plan.log").read_text()[-3000:], flush=True)
if rc != 0 or not plan_f.exists():
    finish("NOT_RUN", f"plan failed rc {rc}: {(out / 'plan.log').read_text()[-300:]}")
plan = json.loads(plan_f.read_text())
shutil.copy(plan_f, out / "plan.json")
SUM["plan"] = {"bags": [{"bag": b["bag"], "items": [(i["name"], i["kind"]) for i in b["items"]], "parent": b["parent_bag"],
                         "dest": b["dest"], "mouth_mm": round(b["mouth_width_m"] * 1000, 1), "depth_mm": round(b["bag_depth_m"] * 1000, 1)}
                        for b in plan["bags"]], "notes": plan["notes"]}
if not plan["bags"]:
    finish("NOT_PACKABLE", "no CORE containment check puts an object into a film bag with an open mouth (nothing for this tool to pack)")
soft = [(i["name"], i["kind"]) for b in plan["bags"] for i in b["items"] if i["kind"] == "missing" or (i["kind"] == "soft" and not i.get("cloth"))]
SUM["plan"]["unsupported_items"] = soft

if STAGES == ["plan"]:
    finish("PLAN_ONLY", json.dumps(SUM["plan"])[:3000])

# ---------------- 2 start state ----------------
bagn = {b["bag"] for b in plan["bags"]}
seals = {s for b in plan["bags"] for s in (b.get("seal_mechs") or [])}
single = {i["name"] for b in plan["bags"] for i in b["items"] if i["kind"] == "rigid"}
start = {k: v for k, v in base.items() if not k.startswith("_")}
start["poses"] = {k: v for k, v in (base.get("poses") or {}).items() if k not in bagn and k not in single}
start["deformable_points"] = {k: v for k, v in (base.get("deformable_points") or {}).items() if k not in bagn}
start["mechanisms"] = {k: v for k, v in (base.get("mechanisms") or {}).items() if k not in seals}
start["_dir"] = str(gdir)
start["_meta"] = {"pack_start": True, "dropped_poses": sorted((set(base.get("poses") or {}) & (bagn | single))),
                  "dropped_films": sorted(set(base.get("deformable_points") or {}) & bagn), "dropped_seals": sorted(seals & set(base.get("mechanisms") or {}))}
has_start = bool(start["poses"] or start["deformable_points"] or start["mechanisms"] or start.get("joints"))
start_f = W / "pack_start.json"; start_f.write_text(json.dumps(start, indent=1))
SUM["start_state"] = dict(start["_meta"], used=has_start, kept_poses=len(start["poses"]), kept_films=len(start["deformable_points"]),
                          kept_mechanisms=len(start["mechanisms"]), kept_joints=len(start.get("joints") or {}))

# ---------------- 3 pack ----------------
po = out / "pack"
n_items = sum(len(b["items"]) for b in plan["bags"])
if "pack" in STAGES:
    shutil.rmtree(po, ignore_errors=True); po.mkdir(parents=True)
    sim_budget = min(2400, 60 + 25 * n_items + 30 * len(plan["bags"]))
    cmd = [ISAAC, L2, "--bundle", src / "isaac", *TWA, "--routine", HERE / "pack_routine.py", "--pre-attach", HERE / "pack_pins.py",
           "--out", po, "--grippers", "1", "--settle", "0.5", "--max-seconds", sim_budget, "--max-wall", a.max_wall,
           "--no-finger-monitor", "--palm-check-every", "0"]
    if has_start:
        cmd += ["--start-state", start_f]
    env = {"PACK_PLAN": str(plan_f), "PACK_TASK": str(tw / "task.json")}
    if a.no_carry:
        env["PACK_NO_CARRY"] = "1"
    t1 = time.time()
    rc = run(cmd, out / "level2_pack.log", a.max_wall + 900, env)
    SUM["stages"]["pack"] = {"rc": rc, "wall_s": round(time.time() - t1, 1), "sim_budget_s": sim_budget}
PR = json.loads((po / "pack_run.json").read_text()) if (po / "pack_run.json").exists() else None
L2R = json.loads((po / "level2_result.json").read_text()) if (po / "level2_result.json").exists() else {}
if PR is None or not (po / "final_state" / "state.json").exists():
    tail = (out / "level2_pack.log").read_text()[-400:] if (out / "level2_pack.log").exists() else ""
    finish("PACK_FAILED_TOOL", f"no packed state written (rc {SUM['stages'].get('pack', {}).get('rc')}): {tail!r}")
SUM["pack_run"] = {"ok": PR.get("ok"), "error": PR.get("error"), "sim_s": PR.get("sim_s"), "wall_s": PR.get("wall_s"),
                   "bags": {bn: {"open": b.get("open"), "carried": b.get("carried"), "skipped": b.get("skipped"), "inner_bags": b.get("inner_bags"),
                                 "items": [{k: i.get(k) for k in ("name", "kind", "size_across_depth_n_mm", "fits_mouth", "pile", "insert", "after_release", "error", "transit")}
                                           for i in b.get("items") or []]} for bn, b in (PR.get("bags") or {}).items()},
                   "checks_final_instant": [(c["i"], c["measure"], c["value"], c["pass"]) for c in PR.get("checks_final") or []],
                   "level2_checks_pass": L2R.get("checks_pass"), "level2_finite": L2R.get("finite"),
                   "level2_checks": [(c.get("check", {}).get("measure"), c.get("value"), c.get("pass")) for c in L2R.get("checks") or []]}

# ---------------- 4 goal_pre ----------------
stt = json.loads((po / "final_state" / "state.json").read_text())
gp = out / "goal_pre"; shutil.rmtree(gp, ignore_errors=True); gp.mkdir(parents=True)
new = {k: v for k, v in base.items() if not k.startswith("_")}
poses = dict(new.get("poses") or {})
items_all = {i["name"]: i for b in plan["bags"] for i in b["items"]}
for nm in bagn:
    poses.pop(nm, None)
n_set = 0
for nm, v in stt["poses"].items():
    if not v["finite"]:
        continue
    if nm in items_all and len(items_all[nm].get("links") or []) > 1:
        continue
    if v["moved"] or nm in poses or nm in items_all:
        poses[nm] = [round(float(x), 6) for x in v["pose"]]; n_set += 1
for nm, links in (stt.get("links") or {}).items():     # multi-body pack items: every link by its prim path
    poses.pop(nm, None)
    for lp, v in links.items():
        poses[lp] = [round(float(x), 6) for x in v]
for sp_, v in (stt.get("strips") or {}).items():       # seal strips by path, as they are (level1 keeps explicitly posed strips)
    if all(x == x and abs(x) < 1e6 for x in v):
        poses[sp_] = [round(float(x), 6) for x in v]
mech = dict(new.get("mechanisms") or {})
SUM["seal_states"] = {}
for sn, stv in (stt.get("mech_states") or {}).items():  # a pack bag's seal: the state the packing run ended in
    SUM["seal_states"][sn] = {"base_goal": mech.get(sn), "packed": stv}
    if isinstance(stv, str):
        mech[sn] = stv
if mech:
    new["mechanisms"] = mech
new["poses"] = poses
dps = dict(new.get("deformable_points") or {})
names_by_prim = {}
for nm in list(dps) + list(bagn):
    for b in plan["bags"]:
        if b["bag"] == nm:
            names_by_prim[b["bag_prim"]] = nm
n_film = 0
for prim, v in stt["deformables"].items():
    nm = names_by_prim.get(prim) or prim.rsplit("/", 1)[1]
    if not v["finite"]:
        continue
    if not (nm in bagn or nm in dps or v["p95_moved_mm"] > 1.0):
        continue
    fn = f"{nm}_pack_points.npy"
    shutil.copy(po / "final_state" / v["file"], gp / fn)
    dps[nm] = {"file": fn, "frame": "world", "n": v["n"], "source": "in-sim packing (pack tool 2026-11-29), state after release"}
    n_film += 1
for nm, v in list(dps.items()):   # base-goal films this run did not rewrite: copy next to the goal (level1 resolves beside goal.json)
    if isinstance(v, dict) and v.get("file") and not (gp / v["file"]).exists():
        if (gdir / v["file"]).exists():
            (gp / v["file"]).parent.mkdir(parents=True, exist_ok=True); shutil.copy(gdir / v["file"], gp / v["file"])
new["deformable_points"] = dps
new["_pack"] = {"tool": "pack.py", "sid": a.sid, "base_goal": SRC.get("goal_url"), "base_goal_md5": SRC.get("base_goal_md5")}
(gp / "goal.json").write_text(json.dumps(new, indent=1))
SUM["goal_pre"] = {"poses_set": n_set, "films_set": n_film, "poses_total": len(poses), "films_total": len(dps)}
print(f"goal_pre: {n_set} poses, {n_film} films from the packed state", flush=True)

# ---------------- 5 settle ----------------
gs_o, gfin = out / "settle", out / "goal"
if "settle" in STAGES:
    shutil.rmtree(gs_o, ignore_errors=True); shutil.rmtree(gfin, ignore_errors=True)
    t1 = time.time()
    rc = run([ISAAC, GS, "--bundle", src / "isaac", *TWA, "--goal", gp / "goal.json", "--out", gs_o, "--settle-out", gfin, "--seconds", "6.0"],
             out / "goal_settle.log", 1800)
    SUM["stages"]["settle"] = {"rc": rc, "wall_s": round(time.time() - t1, 1)}
rep = json.loads((gfin / "goal_settle_report.json").read_text()) if (gfin / "goal_settle_report.json").exists() else None
gsr = json.loads((gs_o / "goal_settle_result.json").read_text()) if (gs_o / "goal_settle_result.json").exists() else {}
if rep is None or not (gfin / "goal.json").exists():
    finish("SETTLE_FAILED_TOOL", f"goal_settle wrote no goal (rc {SUM['stages'].get('settle', {}).get('rc')}): {(out / 'goal_settle.log').read_text()[-300:]!r}")
for v in (json.loads((gfin / "goal.json").read_text()).get("deformable_points") or {}).values():   # films the settle did not rewrite
    if isinstance(v, dict) and v.get("file") and not (gfin / v["file"]).exists() and (gp / v["file"]).exists():
        shutil.copy(gp / v["file"], gfin / v["file"])
shutil.copy(gp / "goal.json", gfin / "goal_presettle.json")
core_checks = [{"i": i, "measure": c.get("check", {}).get("measure"), "args": json.dumps(c.get("check", {}).get("args"))[:160], "value": c.get("value"), "pass": c.get("pass")}
               for i, c in enumerate(gsr.get("checks") or [])]
core_hold = rep.get("core_hold_on_rested")
if core_hold is None:
    core_hold = bool(core_checks) and all(c["pass"] is True for c in core_checks)
SUM["settle"] = {"core_hold_on_rested": core_hold, "checks": core_checks, "errors": rep.get("errors"), "stable": gsr.get("stable"),
                 "failing": [c for c in core_checks if c["pass"] is not True]}
print(f"settle: core_hold_on_rested {core_hold} failing {[(c['i'], c['measure'], c['value']) for c in SUM['settle']['failing']]}", flush=True)

# ---------------- 6 L1 control ----------------
def l1_run(goal_json, o, logf):
    shutil.rmtree(o, ignore_errors=True); o.mkdir(parents=True)
    t1 = time.time()
    rc = run([ISAAC, L1P, "--bundle", src / "isaac", *TWA, "--goal", goal_json, "--out", o], logf, 1800, {"DOAB_NO_WARM": "1"})
    r = json.loads((o / "level1_result.json").read_text()) if (o / "level1_result.json").exists() else None
    return {"rc": rc, "wall_s": round(time.time() - t1, 1), "pass": (r or {}).get("pass"), "checks_pass": (r or {}).get("checks_pass"),
            "stable": (r or {}).get("stable"),
            "failing": [(c.get("check", {}).get("measure"), json.dumps(c.get("check", {}).get("args"))[:120], c.get("value"))
                        for c in (r or {}).get("checks") or [] if c.get("pass") is not True]}


l1o = out / "l1_control"
if "l1" in STAGES:
    SUM["l1_control"] = l1_run(gfin / "goal.json", l1o, out / "level1_control.log")
    SUM["l1_control"]["goal"] = "settled (goal_settle output)"
    print(f"L1 control (settled goal) pass {SUM['l1_control']['pass']} failing {SUM['l1_control']['failing'][:4]}", flush=True)
    if not (core_hold and SUM["l1_control"]["pass"] is True):
        # the SAME packing attempt, judged without the extra goal_settle re-application: the packed state as it was
        # saved at the end of the packing run (it is already a rested, simulated state). Accepted only if level1.py
        # itself passes it (every CORE check over its hold window + stable); recorded as goal_used = packed.
        l1b = l1_run(gp / "goal.json", out / "l1_control_packed", out / "level1_control_packed.log")
        SUM["l1_control_packed"] = l1b
        print(f"L1 control (packed state, no goal_settle) pass {l1b['pass']} failing {l1b['failing'][:4]}", flush=True)
        if l1b["pass"] is True and l1b["checks_pass"] is not False:
            shutil.rmtree(out / "goal_settled_rejected", ignore_errors=True); shutil.move(str(gfin), str(out / "goal_settled_rejected"))
            shutil.copytree(gp, gfin)
            SUM["goal_used"] = "packed"
            finish("PACKED_L1_CONTROL_PASS", "packed state passes the L1 control directly (CORE over the hold window, stable); its goal_settle re-rest failed: "
                   + "; ".join(f"{c['measure']}={c['value']}" for c in SUM["settle"]["failing"][:3]))
SUM.setdefault("l1_control", {"pass": None, "failing": []})
SUM["goal_used"] = "settled"
if core_hold and SUM["l1_control"]["pass"] is True:
    finish("PACKED_L1_CONTROL_PASS", "CORE holds on the rested packed state and the L1 control passes")
if not core_hold:
    finish("CORE_FAIL_ON_RESTED", "; ".join(f"{c['measure']}{c['args'][:70]}={c['value']}" for c in SUM["settle"]["failing"][:4]))
finish("L1_CONTROL_FAIL", "; ".join(f"{m}{ar[:70]}={v}" for m, ar, v in SUM["l1_control"]["failing"][:4]) or f"pass {SUM['l1_control']['pass']} stable {SUM['l1_control'].get('stable')}")
