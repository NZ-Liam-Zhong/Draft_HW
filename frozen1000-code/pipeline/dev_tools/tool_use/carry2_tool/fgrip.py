#!/usr/bin/env python3
"""Level 2 FLOATING-GRIPPER doability per CORE outcome (l2op s645; coordinator 2026-11-20T19:13Z + 2026-11-21T01:42Z).
usage: fgrip.py <sid> --work DIR [--reps 3] [--max-wall 2400] [--jaw-table jaw_widths.tsv] [--release-index URL]
Released bundle + twin + Level 1 goal (mact_source rule, md5-verified; source.json). Start = the released scene start
(no --start-state). One level2.py run per repeat with a floating parallel-jaw gripper (level2 gripper.py, real
contact + friction, no arm) driven by planner_lib (grasp sampling on the object's collision points, collision-free
lift / transit / descend, place, release) + primitives.py for rigid mechanisms (screws, snaps, presses).
Plan = one pick_place per task object with a released goal pose (objects already within 5 mm / 5 deg of it are
'at_goal', not moved), then one mechanism step per rigid mechanism_state check. Checks ON: level2.py scores the
scene's own L1 checks at the end of the run.
Core outcomes per check measure:  place (containment/distance/height/upright/relative_axis_angle/contact on an object;
put_into when the container b is a bag/deformable), articulation (mechanism_state of a rigid mechanism; joint_position),
NOT_MODELLED (seal/zipper/tape/stick mechanisms, coverage, wiped_with, contact_trace, count_over_episode).
Jaw: embodiment-agnostic, sized per scene: stroke = max narrow width of the moved task objects + 24 mm, in [85, 250] mm; objects wider than 226 mm are
GRASP_FAIL(jaw_too_wide) and do not size the jaw (v2, s653)
put_into a bag (v3, s654): bag_spec.py (bag test v2.9) gives the mouth, inward axis and an in-pocket target; level2 runs with
--pre-attach bag_pins.py (kinematic lip + body pins, needs the level2 pre-attach overlay); fgrip_bag_hook.py opens the
mouth, the gripper carries the item to an entry point and inserts it along the inward axis, withdraws; pins closed/released.
(jaw table from the reach run; L2_STROKE env read by the gripper.py overlay); recorded.
Per object (majority over repeats): DOABLE | GRASP_FAIL | CARRY_FAIL | PLACE_FAIL | NOT_RUN, + failing step.
Per scene: DOABLE | NOT_DOABLE(<object>:<step>) | NOT_RUN(<why>); NOT_MODELLED checks listed, never failures.
Joint step (v4, s658): joint_position checks (flaps, lids, doors, drawers) -> fgrip_joint_hook.joint_step: fingertip push
(mech_prims.hinge_arc, fallback primitives.hinge; primitives.slide) to the check value; run BEFORE the picks when the move
opens the joint (closed flaps no longer block grasps) and again AFTER picks/mechanisms for any joint check not holding.
Label fix (v4): planner no_path with an EMPTY gripper -> GRASP_FAIL approach_blocked (CARRY_FAIL only when carrying).
Writes DIR/out/{fgrip_summary.json, verdict.txt, source.json, rep<k>/level2_result.json, level2_rep<k>.log}."""
import argparse, json, math, os, re, shutil, subprocess, sys, time
from collections import Counter
from pathlib import Path
HERE = Path(__file__).resolve().parent
RSS = Path.home() / "rss"
L2D = RSS / "isaac_doab" / "level2"
NM_MECH = ("seal", "zipper", "zip", "tape", "stick", "adhes", "velcro", "glue", "crease", "fold")
NM_MEASURE = ("coverage", "wiped_with", "contact_trace", "count_over_episode")
PLACE_MEASURE = ("containment", "distance", "height", "upright", "relative_axis_angle", "contact")
ap = argparse.ArgumentParser()
ap.add_argument("sid"); ap.add_argument("--work", required=True)
ap.add_argument("--reps", type=int, default=3)
ap.add_argument("--max-wall", type=float, default=2400.0, help="wall s per level2.py run")
ap.add_argument("--wall-per-step", type=float, default=300.0, help="v7: wall s per moving step (scaled wall = max(max-wall, n*this) <= wall-cap)")
ap.add_argument("--wall-cap", type=float, default=5400.0)
ap.add_argument("--deadline-s", type=float, default=0.0, help="v7: whole-driver wall deadline (pool Timeout); later reps shrink or are skipped")
ap.add_argument("--max-seconds", type=float, default=400.0, help="sim s per level2.py run")
ap.add_argument("--plan-only", action="store_true", help="classify + write the routine, no Isaac")
ap.add_argument("--jaw-table", default=str(HERE / "jaw_widths.tsv"))
ap.add_argument("--bag-code", default=str(HERE.parent / "l2op_bag"), help="dir with bag_spec.py, mouth.py, bag_pins.py")
ap.add_argument("--release-md5", default=None); ap.add_argument("--release-index", default=None)
ap.add_argument("--task", choices=("v3", "released"), default="v3", help="v9: CORE checks from scratch/rewrite_v3 (default) or the released twin task")
ap.add_argument("--carry", action="store_true", help="CARRY TEST (l2op s1378, coordinator 2026-11-29T03:05Z option D): fixed-joint attach instead of a physical grasp; verdicts DOABLE_PATH / NOT_DOABLE")
ap.add_argument("--tool", action="store_true", help="TOOL-USE step (tool agent 2026-11-29): screw steps are done with the scene's tool (tool_hook.py); needs --carry")
a = ap.parse_args()
W = Path(a.work); src, out = W / "src", W / "out"
out.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(HERE))
import mact_source


PLANNED = None


def finish(verdict, **kw):
    S = dict({"sid": a.sid, "verdict": verdict}, **kw)
    if PLANNED is not None:   # s1436 (inbox 11-29 17:50Z): task objects only, planned object -> check names
        S.setdefault("planned_objects", PLANNED)
    if globals().get("WALL_RULE"):
        S.setdefault("wall_budget", WALL_RULE)
    (out / "fgrip_summary.json").write_text(json.dumps(S, indent=1, default=str))
    (out / "verdict.txt").write_text(f"{a.sid}\t{verdict}\t{kw.get('line', '')}\n")
    print(f"{a.sid}\t{verdict}\t{kw.get('line', '')}")
    sys.exit(0)


SRC, why = mact_source.resolve(a.sid, W, a.release_md5, a.release_index, False)
if SRC is None:
    (out / "source.json").write_text(json.dumps({"sid": a.sid, "refused": why}, indent=1))
    sys.exit(f"{'FAILED' if why.startswith('FAILED') else 'REFUSED'}: {a.sid}: {why}")
(out / "source.json").write_text(json.dumps(SRC, indent=1, default=str))
print(f"source {SRC['kind']} usda {SRC['scene_usda_md5']} verified {SRC['verified']} ({SRC['reason']})", flush=True)
if a.task != "v3" and (a.sid.startswith("eval_") or not (src / "twin" / "task.json").exists()):
    finish("NOT_RUN", line="eval_* flat package (no twin): adapter not built yet", source=SRC)
gf = W / "level1_goal.json"
# v9 (s1346): v3 CORE task (+ v3 goal when rewrite_v3/goals/<sid>/ has one)
import v3task
V3I = None
TASKF = src / "twin" / "task.json"
if a.task == "v3":
    V3I = v3task.load(a.sid, W)
    if V3I is None:
        finish("NOT_RUN", line="no v3 task.json in scratch/rewrite_v3/v3", source=SRC)
    SRC.update(task="v3", task_url=V3I["url"], task_md5=V3I["md5"], v3_flags=V3I["flags"], v3_core=V3I["n_core"],
               v3_scored=V3I["n_scored"], v3_unscored=[c.get("measure") for c in V3I["unscored"]])
    TASKF = W / "task_v3_scored.json"; TASKF.write_text(json.dumps(V3I["scored"], indent=1))
    if not (src / "twin" / "task.json").exists():   # v9: eval_* flat package (no twin dir): the v3 task is the twin task
        (src / "twin").mkdir(parents=True, exist_ok=True); v3task.install(src / "twin", V3I); SRC["eval_flat_adapter"] = True
    if not V3I["n_scored"]:
        finish("LEVEL2_ONLY", line=f"no measurable v3 CORE check ({V3I['flags'] or 'core ' + str(V3I['n_core'])})", source=SRC)
    if V3I["goal_url"]:
        gf = W / "v3_goal.json"
        SRC["goal_url"] = V3I["goal_url"]
else:
    SRC["task"] = "released"


def _gs_get(url, dst):
    """s664: gcloud cp can fail silently on Spot runners -> gsutil fallback (as robust.py 32fe05fb)."""
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    for cmd in (["gcloud", "storage", "cp", url, str(dst)], ["gsutil", "-q", "cp", url, str(dst)]):
        for _t in range(2):
            subprocess.run(cmd, capture_output=True, text=True)
            if Path(dst).exists():
                return True
    return False


# s664 (v5): older kit releases (VERIFY.json without fr_l1_goal, e.g. de811901) carry no goal_url -> the scene's
# Level 1 goal from_gcp/doability_level1/<sid>/doability/goal.json (same rule as bag_job.sh v2.4); recorded in goal_from
GURL = SRC.get("goal_url")
SRC["goal_from"] = ("v3_goal" if V3I and V3I["goal_url"] else "source") if GURL else None
if not gf.exists() and GURL:
    _gs_get(GURL, gf)
if not gf.exists() and not GURL:
    GURL = f"gs://rss-frozen1000-sync/from_gcp/doability_level1/{a.sid}/doability/goal.json"
    SRC["goal_from"] = "from_gcp_level1_fallback"
    _gs_get(GURL, gf)
if not gf.exists():
    finish("NOT_RUN", line="no released Level 1 goal.json", source=SRC)
goal = json.loads(gf.read_text())
# s664 (v5): goal film files (deformable_points[*].file, relative to the goal) next to the goal -> bag_spec target
_miss = []
for _v in (goal.get("deformable_points") or {}).values():
    _f = _v.get("file") if isinstance(_v, dict) else None
    if _f and not Path(_f).is_absolute() and not (W / _f).exists():
        if not _gs_get(GURL.rsplit("/", 1)[0] + "/" + _f, W / _f):
            _miss.append(_f)
SRC["goal_film_missing"] = _miss
print(f"goal from {SRC['goal_from']} {GURL}; film files missing {_miss}", flush=True)
(out / "source.json").write_text(json.dumps(SRC, indent=1, default=str))
gposes = goal.get("poses") or {}
checks = json.loads(TASKF.read_text())["success"]["checks"]
man = json.loads((src / "isaac" / "manifest.json").read_text()) if (src / "isaac" / "manifest.json").exists() else {}
mtype = {d.get("name"): str(d.get("type") or "") for d in man.get("mechanisms") or []}
deform = set()
for _k in ("cloth", "soft_rest_fit", "rope_bodies", "rods"):
    _v = man.get(_k)
    for _n in (_v.keys() if isinstance(_v, dict) else _v if isinstance(_v, list) else []):
        deform.add(str(_n if isinstance(_n, str) else (_n or {}).get("name", "")).rsplit("/", 1)[-1])


def is_nm_mech(name):
    t = (mtype.get(name, "") + " " + str(name)).lower()
    return any(k in t for k in NM_MECH)


# ---- classify checks -> core outcomes ----
cls, steps, seen, nm, missing, putb = [], [], set(), [], [], {}
_names = sorted(set(gposes) | {str(d.get("name")) for d in man.get("objects") or [] if isinstance(d, dict)})
xchecks = v3task.expand(checks, _names)   # v9: count/fraction -> per-item sub checks (planning only)
for i, c in xchecks:
    m, ar = c.get("measure"), c.get("args") or {}
    obj = ar.get("a") if isinstance(ar.get("a"), str) else None
    if m in NM_MEASURE or (m == "mechanism_state" and is_nm_mech(obj or ar.get("mechanism") or "")):
        cls.append({"i": i, "measure": m, "outcome": "NOT_MODELLED", "object": obj}); nm.append(i); continue
    if m == "mechanism_state":
        cls.append({"i": i, "measure": m, "outcome": "articulation", "object": obj})
        steps.append({"kind": "mechanism", "check_index": i, "check": c, "goal_state": c.get("value")}); continue
    if m == "joint_position":
        cls.append({"i": i, "measure": m, "outcome": "articulation", "object": obj, "joint": ar.get("joint")})
        steps.append({"kind": "joint", "check_index": i, "object": obj, "joint": ar.get("joint"), "op": c.get("op"),
                      "value": c.get("value"), "phase": "pre"}); continue
    b = ar.get("b"); bname = b if isinstance(b, str) else (b or {}).get("frame") if isinstance(b, dict) else None
    oc = "put_into" if (m == "containment" and bname and (bname in deform or "bag" in str(bname).lower()
                                                           or "pouch" in str(bname).lower())) else "place"
    if obj and obj in deform:
        cls.append({"i": i, "measure": m, "outcome": "NOT_MODELLED", "object": obj, "note": "deformable object"}); nm.append(i); continue
    cls.append({"i": i, "measure": m, "outcome": oc if m in PLACE_MEASURE or obj else "other", "object": obj})
    if c.get("end_only"):   # s1434: off-surface count -> scored per object at the end, no carry step
        continue
    if oc == "put_into" and obj:
        putb.setdefault(obj, bname)
    if not obj or obj in seen:
        continue
    seen.add(obj)
    if obj in gposes:
        steps.append({"kind": "pick_place", "object": obj, "goal": [float(v) for v in gposes[obj]], "check_index": i})
    else:
        ders = [xc for _j, xc in xchecks if not xc.get("end_only") and (xc.get("args") or {}).get("a") == obj
                and xc.get("measure") in ("containment", "distance", "height")]
        if ders:
            steps.append({"kind": "pick_place", "object": obj, "goal": None, "derive": ders, "check_index": i})
        else:
            missing.append(obj)
# containers / supports first: an object that is some other check's b goes before the objects placed into/onto it
bs = {str((c.get("args") or {}).get("b")) for _j, c in xchecks}
pp = sorted([s for s in steps if s["kind"] == "pick_place"], key=lambda s: (s["object"] not in bs, (s["goal"] or [0, 0, 9])[2]))
js = [s for s in steps if s["kind"] == "joint"]
ms = [s for s in steps if s["kind"] == "mechanism"]
TOOLS, _unf = [], []
if a.tool:
    # tool objects of the scene (manifest / goal object names), by class; accessories (bits, cables, cradles, cases) are not tools
    def _tcls(n):
        n = n.lower()
        if re.search(r"(bit|cable|(^|_)cord($|_)|cradle|extension|_set|case|holder|rail|stand|tray|box|charger|battery|chuck|connector|plug|socket_strip|outlet|button|trigger|handle_|_handle)", n):
            return None
        if "allen" in n or "hex_key" in n or "hexkey" in n or "hex_wrench" in n:
            return "hexkey"
        if "wrench" in n or "spanner" in n or "ratchet" in n:
            return "wrench"
        if re.search(r"(drill|(power|pneumatic|cordless|electric|impact|socket|nut)_?(screw)?(driver|tool|gun|wrench)|nutrunner)", n):
            return "power"
        if "precision" in n:
            return "precision"
        if "screwdriver" in n or re.search(r"(^|_)driver($|_)", n):
            return "screwdriver"
        return None
    _tn = sorted(set(_names) | {str(d) for d in man.get("objects") or [] if isinstance(d, str)} | {str(o.get("name")) for o in ((V3I or {}).get("task") or {}).get("objects") or [] if isinstance(o, dict)})
    _mb = {str(x).rsplit("/", 1)[-1] for d in man.get("mechanisms") or [] for x in d.get("bodies") or []}
    TOOLS = [{"name": n, "cls": _tcls(n)} for n in _tn if _tcls(n) and n not in deform and n not in mtype and n not in _mb]
    # unfasten first: screw steps that loosen (goal loose / threaded) run before the picks (a screwed-down part cannot be
    # lifted); fastening steps (seated) stay after them. A tool step that cannot reach its screw is retried after the picks.
    _unf = [s for s in ms if mtype.get((s["check"].get("args") or {}).get("a")) == "screw" and s.get("goal_state") in ("loose", "threaded")]
    ms = [s for s in ms if s not in _unf]
steps = js + _unf + pp + ms + [dict(s, phase="post") for s in js]
# s1436 (USER RULE 11-29 17:50Z): Level 2 plans TASK OBJECTS ONLY = 'a' of a CORE check other than no_object_off_surface
# (count/fraction items included) or a mechanism/joint a CORE check names. Background objects are obstacles only.
def _cn(i):
    c = checks[i]; ar = c.get("args") or {}
    if c.get("name"):
        return f"#{i} {c['name']}"
    tgt = ar.get("a") or ar.get("prefix") or ar.get("match") or ("items" if ar.get("items") else "")
    sub = (ar.get("check") or {}).get("measure") if isinstance(ar.get("check"), dict) else None
    b = ar.get("b") if isinstance(ar.get("b"), str) else (ar.get("check") or {}).get("args", {}).get("b") if sub else None
    return f"#{i} {c.get('measure')}{'/' + sub if sub else ''}({tgt}{',' + str(b) if b else ''})"
PLANNED = {"rule": "task objects only (off-surface scored at end)", "objects": {}, "end_only_scored": sorted({str((c.get("args") or {}).get("a")) for _j, c in xchecks if c.get("end_only")})}
for _s in steps:
    if _s.get("phase") == "post":
        continue
    if _s["kind"] == "pick_place":
        _k = _s["object"]
        _ix = sorted({_j for _j, c in xchecks if not c.get("end_only") and (c.get("args") or {}).get("a") == _k})
    elif _s["kind"] == "joint":
        _k, _ix = f"{_s.get('object')}:joint:{_s.get('joint')}", [_s["check_index"]]
    else:
        _ar = _s["check"].get("args") or {}
        _k, _ix = f"mechanism:{_ar.get('a') or _ar.get('mechanism')}", [_s["check_index"]]
    PLANNED["objects"].setdefault(_k, {"kind": _s["kind"], "checks": []})["checks"] += [_cn(_j) for _j in _ix if _cn(_j) not in PLANNED["objects"].get(_k, {}).get("checks", [])]
print("planned_objects:", json.dumps({k: v["checks"] for k, v in PLANNED["objects"].items()}), "| end-only (not planned):", len(PLANNED["end_only_scored"]), flush=True)
if not steps:
    finish("NOT_RUN", line=f"no testable core outcome (not_modelled {len(nm)}, missing goal {missing})", checks=cls, source=SRC)
# ---- bag specs (v3): one per put_into item; pins for the first bag only ----
bag_specs, bag_env = {}, None
for s in pp:
    if s["object"] not in putb:
        continue
    sf = W / f"bagspec_{s['object'].replace('/', '_')}.json"
    try:
        r = subprocess.run([sys.executable, "-P", str(Path(a.bag_code) / "bag_spec.py"), "--usda", str(src / "isaac" / "scene.usda"),
                            "--task", str(TASKF), "--bag", putb[s["object"]], "--item", s["object"],
                            "--goal", str(gf), "--out", str(sf)], capture_output=True, text=True, timeout=900,
                           cwd=str(a.bag_code))
        sp = json.loads(sf.read_text()) if r.returncode == 0 and sf.exists() else None
        why_b = None if sp else f"bag_spec rc {r.returncode}: {(r.stdout + r.stderr).strip()[-300:]}"
    except Exception as e:  # noqa: BLE001
        sp, why_b = None, f"bag_spec error {e}"
    if sp and not sp.get("item_rigid", True):
        sp, why_b = None, "item not rigid"
    if sp and str(sp.get("item_pick", "")).startswith("requested item covered"):
        sp, why_b = None, sp["item_pick"]
    if sp and bag_env is not None and sp["bag_prim"] != json.loads(Path(bag_env).read_text())["bag_prim"]:
        sp, why_b = None, "second bag (pins for the first bag only)"
    if sp is None:
        bag_specs[s["object"]] = {"bag": putb[s["object"]], "open_step": False, "why": why_b}
        continue
    bag_env = bag_env or str(sf)
    s["bagspec"] = {k: sp[k] for k in ("item", "bag", "bag_prim", "mouth_centre", "inward", "item_half_along_n_m",
                                       "item_half_along_inward_m", "target")}
    bag_specs[s["object"]] = {"bag": putb[s["object"]], "open_step": True, "spec": str(sf.name), "target_from": sp.get("target_from")}
pre_attach_ok = "--pre-attach" in (L2D / "level2.py").read_text()
if bag_env and not pre_attach_ok:
    for s in pp:
        if s.pop("bagspec", None):
            bag_specs[s["object"]].update(open_step=False, why="level2.py has no --pre-attach (run with the level2 bag overlay)")
    bag_env = None
RETRY = '''# ---- fgrip v7 (l2op): retry objects whose grasp/approach was blocked, after other objects have moved ----
for _pass in range(3):
    _todo = [(_n, _v) for _n, _v in list(_FG_DEFER.items()) if _FG_NPL[0] > _v[1]]
    if not _todo:
        break
    for _n, (_s, _pl) in _todo:
        _FG_DEFER.pop(_n, None)
        status(object=_n, status="retry_deferred", retry_pass=_pass + 1, placed_since=_FG_NPL[0] - _pl)
        try:
            pick_place(_s)
        except Exception as _exc:  # noqa: BLE001
            import traceback as _tb
            status(object=_n, status="error", detail=_tb.format_exc()[-1500:])
'''
# ---- jaw ----
stroke, jaw_src = 85.0, "default"
try:
    for ln in Path(a.jaw_table).read_text().splitlines()[1:]:
        f = ln.split("\t")
        if f[0] == a.sid:
            ws = dict(kv.rsplit(":", 1) for kv in f[3].split(",") if ":" in kv)
            mv = []
            for s in pp:
                if s["kind"] != "pick_place" or s["object"] not in ws:
                    continue
                w = float(ws[s["object"]])
                if w + 24.0 > 250.0 and not a.carry:      # no parallel jaw up to 250 mm can close on it: report, don't size the jaw to it
                    s["too_wide_mm"] = w
                else:
                    mv.append(w)
            if mv:
                stroke, jaw_src = min(250.0, max(85.0, max(mv) + 24.0)), f"jaw table ({len(mv)} moved objects)"
except Exception as e:  # noqa: BLE001
    jaw_src = f"default (jaw table error {e})"
PLAN = {"steps": steps, "all_objects": True, "operation": "fgrip core outcomes", "checks": [c["i"] for c in cls], "tools": TOOLS}
if a.tool:
    print("tools:", json.dumps(TOOLS), "| screw steps first (unfasten):", len(_unf), flush=True)
lib = (L2D / "planner_lib.py").read_text()
cut = "\n_placed = 0\nfor _st in PLAN[\"steps\"]:"
assert cut in lib, "planner_lib main loop marker not found"
pre, post = lib.split(cut, 1)
M4 = "for _gr in grippers:\n    _tp = _gr.target_pos\n"
assert post.count(M4) == 1, "planner_lib retreat marker not found"
post = post.replace(M4, RETRY + ("_t_finish()  # tool-use: deferred screw steps, tool put down\n" if a.tool else "") + ("world.wait(2.0)  # carry test: hold window before the retreat/scoring\n" if a.carry else "") + M4)
M3 = '        elif _st["kind"] == "mechanism":\n'
assert post.count(M3) == 1, "planner_lib main loop mechanism branch not found"
post = post.replace(M3, '        elif _st["kind"] == "joint":\n            _ok = bool(joint_step(_st))\n            _placed += _ok and _st["phase"] == "post"\n' + M3)
M1 = "        place = (p2[0], p2[1], p2[2] + 0.008)\n"
M2 = "        # descend: fast to 5 cm above, then in 4 mm steps watching for contact\n"
assert pre.count(M1) == 1 and pre.count(M2) == 1, "planner_lib place/descend markers not found"
pre = pre.replace(M1, M1 + "        _bx = _BAGX.get(name)\n        if _bx:\n            place = _bx[\"pre\"]  # fgrip v3: transit to the bag mouth entry\n")
pre = pre.replace(M2, "        if _bx:\n            return _bag_insert(car, name, pf, qf, q2, _bx)\n" + M2)
M5 = "        rid = car.riders(p_h, q_h)\n"
assert pre.count(M5) == 1, "planner_lib riders call not found"
pre = pre.replace(M5, "        rid = _fg_riders(car, p_h, q_h, name)  # fgrip v8\n")
hook = '''
# ---- fgrip (l2op): objects already at their goal pose are not moved ----
_pp_lib = pick_place
_FG_ST, _FG_DEFER, _FG_NPL = {}, {}, [0]
_status_lib = status
def status(**kw):
    # fgrip v7: remember statuses per object; count placements (a placement can clear a blocked grasp/approach)
    _FG_ST.setdefault(kw.get("object"), []).append((kw.get("status"), str(kw.get("detail", ""))))
    if kw.get("status") in ("placed", "mechanism_done", "joint_done"):
        _FG_NPL[0] += 1
    _status_lib(**kw)

def pick_place(step, attempts=4, _keep_margin=False):
    _n, _g = step["object"], step.get("goal")
    if _g and len(_g) == 3 and resolve_name(_n):   # s1347: goal [x,y,z] = keeps its orientation (level1 goal format; eval goals)
        _g = step["goal"] = list(_g) + list(world.pose(_n)[1])
    if _g and resolve_name(_n):
        _p, _q = world.pose(_n)
        _d = math.dist(_p, _g[:3]); _a = qang(_q, _g[3:7]) if len(_g) >= 7 else 0.0
        if _d < 0.005 and _a < 5.0:
            status(object=_n, status="at_goal", d_mm=round(_d * 1000, 1), deg=round(_a, 1))
            return True
    if step.get("too_wide_mm"):
        status(object=_n, status="no_grasp", detail=f"jaw_too_wide: narrow width {step['too_wide_mm']:.0f} mm + 24 > 250 mm jaw cap")
        return False
    status(object=_n, status="start_step", jaw_stroke_m=STROKE)
    _sp = _BAGSP.get(_n)
    if _sp:
        _BAGX[_n] = _bag_open(_sp)
        step = dict(step, goal=list(_sp["target"]["p"]) + list(_sp["target"]["q"]))
    _fg_snapshot()
    _r = False
    try:
        _r = _pp_lib(step, attempts, _keep_margin)
        return _r
    finally:
        if not _r:
            _grasp_diag(_n)
            _ls = [x for x in _FG_ST.get(_n, []) if x[0] not in ("grasp_diag", "start_step")]
            if _ls and not _sp and (_ls[-1][0] == "no_grasp" and "all collide" in _ls[-1][1] or
                                    _ls[-1][0] == "no_path" and "empty gripper" in _ls[-1][1]):
                _FG_DEFER[_n] = (step, _FG_NPL[0])   # nothing was moved: retry after a later placement
        if _sp and _n == _BAG_LAST[0]:
            _bag_close(_n)

_FG_POSE0 = {}
def _fg_snapshot():
    # fgrip v8: body positions before this pick (to tell real riders from side-touching neighbours)
    _FG_POSE0.clear()
    for _nm, _pa in list(getattr(world, "paths", {}).items()):
        try:
            _FG_POSE0[_pa] = world.pose(_pa)[0]
        except Exception:  # noqa: BLE001
            pass

def _fg_placed_paths():
    _o = set()
    for _nm, _sts in _FG_ST.items():
        if _nm and any(x[0] in ("placed", "at_goal") for x in _sts):
            _o.add(getattr(world, "paths", {}).get(_nm, _nm))
    return _o

def _fg_riders(car, p, q, name):
    # fgrip v8: a touching body rides along only if it rose with the held object (>= half its lift) and is not a task
    # object already placed; others stay obstacles (d40 s723: placed pencil_49 ignored while pencil_50 was carried)
    _ign0 = tuple(car.ign)
    _rid = car.riders(p, q)
    if not _rid:
        return _rid
    _pa = getattr(world, "paths", {}).get(name, name)
    _p0 = _FG_POSE0.get(_pa)
    _dz = (p[2] - _p0[2]) if _p0 is not None else None
    _placed, _keep, _drop = _fg_placed_paths(), [], []
    for _r in _rid:
        _r0 = _FG_POSE0.get(_r)
        try:
            _rz = world.pose(_r)[0][2]
        except Exception:  # noqa: BLE001
            _rz = None
        if _r in _placed:
            _drop.append((_r, "placed"))
        elif _dz is not None and _dz > 0.005 and _r0 is not None and _rz is not None and (_rz - _r0[2]) < 0.5 * _dz:
            _drop.append((_r, f"rose {(_rz - _r0[2]) * 1000:.1f} of {_dz * 1000:.1f} mm"))
        else:
            _keep.append(_r)
    car.ign = _ign0 + tuple(_keep)
    if _drop:
        status(object=name, status="riders_filtered", kept=_keep[:6], dropped=[list(x) for x in _drop[:6]])
    return _keep

def _grasp_diag(_n):
    # fgrip v6 diagnostic: thin parts vs their support (all grasps colliding with the worktop?)
    try:
        import collections as _co
        _p, _q = world.pose(_n)
        _P = world_points(_n, _p, _q)
        _lo, _hi = _P.min(0), _P.max(0)
        _c = (_lo + _hi) / 2
        _st = find_support(float(_c[0]), float(_c[1]), 0.004, 0.004, float(_lo[2]) + 0.02, float(_lo[2]) - 0.05, ("/World/Doab", obj_path(_n)))
        _kc = _co.Counter(c["kind"] for c in grasp_candidates(_n))
        status(object=_n, status="grasp_diag", zbot=round(float(_lo[2]), 4), ext_mm=[round(float(x) * 1000, 1) for x in _hi - _lo],
               support_top=None if _st is None else round(_st, 4),
               gap_mm=None if _st is None else round((float(_lo[2]) - _st) * 1000, 2),
               margins=list(_M), rej=_GDBG.get(_n), cand_kinds=dict(_kc))
    except Exception as _e:  # noqa: BLE001
        status(object=_n, status="grasp_diag", error=repr(_e)[:200])
''' + (HERE / "fgrip_bag_hook.py").read_text() + (HERE / "fgrip_joint_hook.py").read_text() + ((HERE / "carry_hook.py").read_text() if a.carry else "") + ((HERE / "tool_hook.py").read_text() if a.tool else "")
routine = W / "fgrip_routine.py"
routine.write_text(f"# generated by fgrip.py for {a.sid}\nimport json as _plan_json\nPLAN = _plan_json.loads({json.dumps(json.dumps(PLAN))})\n"
                   + pre + hook + cut + post)
if a.plan_only:
    print(json.dumps({"plan": PLAN, "checks": cls, "jaw": [stroke, jaw_src], "missing": missing, "bag": bag_specs}, default=str)[:6000]); sys.exit(0)
tw = W / "twin"
if not tw.exists():
    shutil.copytree(src / "twin", tw, symlinks=True, ignore=shutil.ignore_patterns("doability", "run", "*.mp4"))
if V3I:
    v3task.install(tw, V3I)
(tw / "run").mkdir(exist_ok=True)
TWA = v3task.bundle_args(a.sid, W, tw, SRC)   # s1347: eval_* -> --task/--info (Isaac-native eval mode)
need_two = bool(a.carry)   # carry test: 2 grippers (second = handover)
reps = []
rsteps = [s for s in steps if not (s["kind"] == "joint" and s["phase"] == "post")]


def skey(s):
    return f"joint:{s.get('joint') or s['check_index']}" if s["kind"] == "joint" else s.get("object") or f"check{s['check_index']}"

nmov = len(steps)
wall = max(a.max_wall, min(a.wall_cap, a.wall_per_step * nmov))
N_TASK_OBJ = max(1, len((PLANNED or {}).get("objects") or {}))
WALL_RULE = None
if a.carry:   # s1443 coordinator 19:09Z: per-scene wall budget = max(30 min, 3 min x planned task objects), no flat cap (job Timeout still bounds it)
    wall = max(1800.0, 180.0 * N_TASK_OBJ)
    WALL_RULE = f"max(1800 s, 180 s x {N_TASK_OBJ} task objects) = {wall:.0f} s"
    print("scene wall budget:", WALL_RULE, flush=True)
T0 = time.time(); reps_cut = None
for k in range(1, a.reps + 1):
    wk = wall
    if a.deadline_s > 0:
        left = a.deadline_s - (time.time() - T0) - 900.0
        if left < min(wall, 1200.0):
            reps_cut = f"rep {k}+ skipped: {left + 900:.0f} s left of deadline {a.deadline_s:.0f} s"
            print(reps_cut, flush=True); break
        wk = min(wall, left)
    for n_gr in ((2,) if need_two else (1, 2)):
        o = out / f"rep{k}"; shutil.rmtree(o, ignore_errors=True); o.mkdir(parents=True)
        env = dict(os.environ, OMNI_KIT_ACCEPT_EULA="YES", L2_STROKE=f"{stroke / 1000:.4f}")
        if a.carry:   # carry v2: per-object budget = 2x the fair share of the run budget (wall and sim)
            _ms = max(a.max_seconds, min(1500.0, 25.0 * len(rsteps)))
            env["CARRY_OBJ_WALL"] = f"{max(240.0, 2.0 * wk / max(1, nmov)):.0f}"
            env["CARRY_OBJ_SIM"] = f"{max(90.0, 2.0 * _ms / max(1, nmov)):.0f}"
        if bag_env:
            env["BAG_SPEC"] = bag_env
        cmd = [RSS / "isaac" / "bin" / "python", L2D / "level2.py", "--bundle", src / "isaac", *TWA,
               "--routine", routine, "--out", o, "--grippers", n_gr, "--max-seconds", max(a.max_seconds, min(1500.0, 25.0 * len(rsteps))),
               "--max-wall", round(wk), "--palm-rule", "strict"] + (
                  ["--pre-attach", Path(a.bag_code) / "bag_pins.py"] if bag_env else [])
        with open(out / f"level2_rep{k}.log", "w") as f:
            try:
                rc = subprocess.run([str(c) for c in cmd], stdout=f, stderr=subprocess.STDOUT, env=env, timeout=wk + 900).returncode
            except subprocess.TimeoutExpired:
                rc = "timeout"
        try:
            lg = json.loads((o / "level2_log.json").read_text())
        except Exception:  # noqa: BLE001
            lg = {}
        evs = []
        for m in lg.get("messages") or []:
            if m.startswith("PLANNER ") or m.startswith("PRIMITIVE "):
                try:
                    evs.append(dict(json.loads(m.split(" ", 1)[1]), _tag=m.split(" ", 1)[0]))
                except Exception:  # noqa: BLE001
                    pass
        if n_gr == 1 and any(e.get("status") == "need_two" for e in evs):
            need_two = True
            continue
        break
    res = json.loads((o / "level2_result.json").read_text()) if (o / "level2_result.json").exists() else {}
    ch = res.get("checks") or []
    MG = v3task.margins(ch)   # s1349: slack to threshold per check (coordinator 20:11Z)
    objs = {}
    for s in rsteps:
        key = skey(s)
        if s["kind"] == "joint":
            mine = [e for e in evs if e.get("check") == s["check_index"] and str(e.get("status", "")).startswith("joint_")]
        else:
            mine = [e for e in evs if (e.get("object") == s.get("object") and s.get("object") and "check" not in e) or
                    (s["kind"] == "mechanism" and e.get("check") == s["check_index"])]
        st = [e.get("status") for e in mine]
        idx = [c["i"] for c in cls if c["object"] == s.get("object") and c["outcome"] not in ("NOT_MODELLED", "articulation")] \
            if s.get("object") and s["kind"] == "pick_place" else [s["check_index"]]
        cp = [ch[i].get("pass") if i < len(ch) else None for i in idx]
        if s.get("object"):   # carry v2: a failing count(...) check passes for this object when it is in the check's own passing list
            cp = [(s["object"] in ((ch[i].get("detail") or {}).get("passing") or [])) if (
                p_ is False and checks[i]["measure"] == "count" and isinstance((ch[i].get("detail") or {}).get("passing"), list)) else p_
                for i, p_ in zip(idx, cp)]
        fails = [f"{checks[i]['measure']}={ch[i].get('value')}" for i, p in zip(idx, cp) if p is False]
        if not mine:
            if res and (lg.get("budget_exceeded") or rc == "timeout"):
                v, step = "NOT_RUN", f"TOOL budget: scene wall budget {wk:.0f} s used up" + (f" ({WALL_RULE})" if WALL_RULE and wk >= wall else " (job deadline)")
            else:
                v, step = "NOT_RUN", "not reached (budget/earlier error)" if res else f"level2 rc {rc}, no result"
        elif "budget_object" in st and "placed" not in st:
            v, step = "NOT_RUN", "TOOL budget: " + str(next(e for e in mine if e.get("status") == "budget_object").get("detail", ""))[:160]
        elif "error" in st:
            v, step = "NOT_RUN", "tool error: " + str(next(e for e in mine if e.get("status") == "error").get("detail", ""))[-200:]
        elif s["kind"] == "joint":
            fin = [e for e in mine if e.get("status") in ("joint_done", "joint_failed", "joint_held")]
            last = fin[-1] if fin else mine[-1]
            v, step = ("DOABLE", "") if not fails and cp and cp[0] is True else (
                "OPERATE_FAIL", f"{last.get('status')} {last.get('phase')} {last.get('prim_status', '')}: value {last.get('value')} "
                                f"target {last.get('target')} {str(last.get('detail', ''))[:100]}" if not fails or last.get("status") == "joint_failed"
                else "checks: " + ",".join(fails))
        elif s["kind"] == "mechanism":
            _mf = next((e for e in reversed(mine) if e.get("status") in ("mechanism_failed", "mechanism_done")), mine[-1])
            if "mechanism_done" not in st and "tool_deferred" in st and "mechanism_failed" not in st:
                _mf = next(e for e in reversed(mine) if e.get("status") == "tool_deferred")
                _mf = dict(_mf, prim_status="no_engage")
            v, step = ("DOABLE", "") if "mechanism_done" in st and not fails else \
                ("OPERATE_FAIL", f"{_mf.get('prim_status')}: {str(_mf.get('detail', ''))[:200]}" if "mechanism_done" not in st else "checks: " + ",".join(fails))
        elif "joint_op_failed" in st:   # s1447: joint-held task body operated as a joint step, target not reached
            v, step = "OPERATE_FAIL", "joint-held body: " + str(next(e for e in mine if e.get("status") == "joint_op_failed").get("detail", ""))[:160]
        elif "placed" in st or "at_goal" in st:
            v, step = ("DOABLE", "") if not fails else ("PLACE_FAIL", "checks: " + ",".join(fails))
        elif any(x in st for x in ("no_grasp", "need_two", "attached", "attach_failed")):
            b = next(e for e in mine if e.get("status") in ("no_grasp", "need_two", "attached", "attach_failed"))
            v, step = "GRASP_FAIL", f"{b['status']}: {str(b.get('detail', ''))[:160]}"
        elif "no_path" in st and "empty gripper" in str(next(e for e in mine if e.get("status") == "no_path").get("detail", "")):
            v, step = "GRASP_FAIL", "approach_blocked: " + str(next(e for e in mine if e.get("status") == "no_path").get("detail", ""))[:150]
        elif "no_path" in st and "no Level 1 goal" in str(next(e for e in mine if e.get("status") == "no_path").get("detail", "")):
            v, step = "NOT_RUN", "no goal pose: " + str(next(e for e in mine if e.get("status") == "no_path").get("detail", ""))[:150]
        elif any(x in st for x in ("slipped", "no_path")):
            b = next(e for e in mine if e.get("status") in ("slipped", "no_path"))
            v, step = "CARRY_FAIL", f"{b['status']}: {str(b.get('detail', ''))[:160]}"
        else:
            v, step = "NOT_RUN", f"statuses {st[-3:]}"
        if a.carry and v == "GRASP_FAIL" and "NOT_RUN_SOFT" in step:
            v = "NOT_RUN_SOFT"
        _tu = None
        if a.tool and s["kind"] == "mechanism":   # tool-use evidence per screw step
            _td = [e for e in mine if e.get("status") == "tool_drive"]
            _tm = [e for e in mine if e.get("status") in ("mechanism_done", "mechanism_failed")]
            _al = [e for e in mine if e.get("status") == "tool_already"]
            _tu = {"via": ("tool:" + str(_td[-1].get("tool"))) if _td and _tm and _tm[-1].get("via") == "tool" else
                   (("already(self-changed)" if any(e.get("self_changed") for e in _al) else "already") if _al and _tm and _tm[-1].get("via") == "tool" else
                    "tool_attempt+fingertip" if any(e.get("status") in ("tool_unusable", "tool_deferred") for e in mine) else "fingertip"),
                   "drive": [{k: v for k, v in e.items() if k not in ("_tag", "check")} for e in _td][-2:] or None,
                   "start": [str(e.get("detail"))[:200] for e in mine if e.get("status") == "tool_screw_start"] or None,
                   "n_steps_done": sum(1 for e in _tm if e.get("status") == "mechanism_done"), "n_steps_failed": sum(1 for e in _tm if e.get("status") == "mechanism_failed"),
                   "n_tool_engaged": sum(1 for e in _td if e.get("result") == "engaged"),
                   "n_done_by_tool": sum(1 for e in _tm if e.get("status") == "mechanism_done" and e.get("via") == "tool" and not str(e.get("detail", "")).startswith("already")),
                   "already": [{k: e.get(k) for k in ("mech", "state", "state_at_run_start", "self_changed")} for e in mine if e.get("status") == "tool_already"] or None,
                   "neg": [{k: v for k, v in e.items() if k not in ("_tag", "check")} for e in mine if e.get("status") == "tool_neg"] or None,
                   "why_not": [str(e.get("detail"))[:300] for e in mine if e.get("status") in ("tool_unusable", "tool_deferred", "tool_none")] or None}
        _t1 = [e.get("t1") for e in mine if e.get("status") == "obj_window"]
        objs[key] = {"verdict": v, "step": step, "statuses": st, "checks": dict(zip(idx, cp)),
                     "t_end": max(_t1) if _t1 and all(x is not None for x in _t1) else None, "tool_use": _tu,
                     "bag": [e for e in mine if str(e.get("status", "")).startswith("bag_") or e.get("bag_insert")] or None,
                     "grip_force_peak_n": res.get("finger_force_peak_n"), "margins": [m for m in MG if m["i"] in idx]}
    vs = res.get("valid_strict", res.get("valid"))
    reps.append({"rep": k, "rc": rc, "grippers": n_gr, "valid_strict": vs, "valid_relaxed": res.get("valid_relaxed"),
                 "invalid_reasons": (res.get("invalid_reasons_strict") or res.get("invalid_reasons") or [])[:3],
                 "checks_pass": res.get("checks_pass"), "finite": res.get("finite"), "objects": objs, "margins": MG,
                 "max_wall_s": round(wk), "routine_wall_s": lg.get("routine_wall_s"), "budget_exceeded": lg.get("budget_exceeded")})
    print(f"rep {k} rc {rc} gr {n_gr} valid_strict {vs} " + " ".join(f"{n}:{d['verdict']}" for n, d in objs.items()), flush=True)
if not reps:   # v9: deadline left no time for any repeat
    finish("NOT_RUN", line=reps_cut or "no repeat ran", source=SRC, plan=PLAN)
# ---- aggregate (majority per object; guard-invalid runs (palm contact, etc.) make the object at most PLACE_FAIL) ----
per = {}
for s in rsteps:
    key = skey(s)
    vv = []
    for r in reps:
        d = r["objects"].get(key) or {"verdict": "NOT_RUN", "step": "-"}
        v = d["verdict"]
        if v == "DOABLE" and r["valid_strict"] is False:
            # carry v2: the guard is charged to the object being handled when it tripped and to every later object;
            # objects finished (placed, window closed) before the first guard time keep their verdict
            _tg = [float(x) for x in re.findall(r"t=([0-9.]+)s", " ".join(map(str, r["invalid_reasons"])))]
            if a.carry and _tg and d.get("t_end") is not None and d["t_end"] < min(_tg):
                d = dict(d, step=f"(guard at t={min(_tg)}s after this object finished)")
            else:
                v, d = "GUARD_FAIL", dict(d, step="guard: " + "; ".join(map(str, r["invalid_reasons"]))[:160])
        vv.append((v, d["step"]))
    cnt = Counter(v for v, _ in vv)
    maj = cnt.most_common(1)[0][0]
    per[key] = {"kind": s["kind"], "verdict": maj, "counts": dict(cnt), "marginal": len(cnt) > 1,
                "step": next((st for v, st in vv if v == maj and st), ""),
                "margin_min": v3task.min_margins([(r["objects"].get(key) or {}).get("margins") for r in reps]),
                "tool_use": next(((r["objects"].get(key) or {}).get("tool_use") for r in reps if (r["objects"].get(key) or {}).get("tool_use")), None),
                "outcome": "articulation" if s["kind"] != "pick_place" else
                next((c["outcome"] for c in cls if c["object"] == s.get("object") and c["outcome"] != "articulation"), "?")}
if a.carry:   # carry test labels: DOABLE_PATH | NOT_DOABLE(<old fail class>: step) | NOT_RUN
    for d in per.values():
        if d["verdict"] == "DOABLE":
            d["verdict"] = "DOABLE_PATH"
        elif d["verdict"] not in ("NOT_RUN", "NOT_RUN_SOFT"):
            d["fail_class"] = {"GRASP_FAIL": "ATTACH", "CARRY_FAIL": "CARRY", "PLACE_FAIL": "PLACE_HOLD", "GUARD_FAIL": "GUARD", "OPERATE_FAIL": "OPERATE"}.get(d["verdict"], d["verdict"])
            d["step"] = d["fail_class"] + ": " + d["step"]; d["verdict"] = "NOT_DOABLE"
bad = [(k, d) for k, d in per.items() if d["verdict"] not in ("DOABLE", "DOABLE_PATH")]
if all(d["verdict"] == "NOT_RUN" for d in per.values()):
    v = "NOT_RUN"
elif a.carry and bad and not any(d["verdict"] == "NOT_DOABLE" for _, d in bad):   # carry v2: only NOT_RUN / NOT_RUN_SOFT left
    v = "NOT_RUN_SOFT" if any(d["verdict"] == "NOT_RUN_SOFT" for _, d in bad) else "NOT_RUN"
else:
    v = ("DOABLE_PATH" if a.carry else "DOABLE") if not bad else "NOT_DOABLE"
first = f"{bad[0][0]}:{bad[0][1]['verdict']}:{bad[0][1]['step'][:100]}" if bad else ""
oc = Counter(f"{d['outcome']}:{d['verdict']}" for d in per.values())
line = (f"{v}{'(' + first + ')' if bad else ''}\tobjects {dict(Counter(d['verdict'] for d in per.values()))}\toutcomes {dict(oc)}"
        f"\tnot_modelled {len(nm)}\tmissing_goal {missing}\tjaw {stroke:.0f} mm\treps {len(reps)}")
finish(v, line=line, tools=TOOLS, per_object=per, reps=reps, checks=cls, not_modelled=nm, missing_goal=missing,
       jaw_stroke_mm=stroke, jaw_source=jaw_src, margin_min=v3task.min_margins([r.get("margins") for r in reps]), wall_per_rep_s=wall, reps_cut=reps_cut, plan=PLAN, source=SRC, bag=bag_specs)
