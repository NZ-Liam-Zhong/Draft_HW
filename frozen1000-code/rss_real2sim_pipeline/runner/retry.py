"""After a twin fails the Isaac gates: how badly, what the repair agent is told, and whether its repair cheated.

The runner builds a twin, exports it and runs the gates. A failure is then

- **local**: a few bodies (at most a third of the measured ones, and none more than 1 m) or one deformable. The
  layout is right; a repair session on the same folder, told exactly what failed, fixes it in place.
- **scene-wide**: most of the scene moves, something moves a metre or more, the state blows up, or RoboSimStudio's
  own settle threw many bodies out. The layout is wrong at its root; a repair would keep it. The twin is rebuilt
  from a fresh folder.

A repair is held to rules (no freezing, no removing, the gates are fixed): ``guard`` compares the exported stages
before and after, and a repair that broke a rule is not kept, whatever the gates say.
"""

from __future__ import annotations
import re  # guard (2026-11-06)

import json
from pathlib import Path

SCENE_WIDE_DRIFT_M = 1.0
SCENE_WIDE_SHARE = 1 / 3
LOCAL_MIN_BODIES = 3  # a small scene with 2 bad bodies of 4 is still a local failure
LOCAL_MAX_BODIES = 20  # more than this (bodies or deformables) is no 30-min repair, whatever the share
# (019fe477: 362 of 1593 bodies, 019ff123: 63 of 133 deformables were both "local")
NEAR_M = 0.024  # 80 % of the relaxed rest bar: "near" it
GROUP_MIN_NEAR = 4  # this many near the bar (and at least twice the number over it) = a group settling, not one body


def _near(chk: dict) -> list[dict]:
    """Bodies just under the rest bar. Older reports lack the list: their worst five stand in."""
    if "rest_near_failures" in chk:
        return chk["rest_near_failures"]
    return [w for w in chk.get("worst_drift") or [] if w.get("drift_m") is not None and NEAR_M <= w["drift_m"] < 0.03]


def _load(path: Path) -> dict:
    try:
        return json.loads(path.read_text())
    except (FileNotFoundError, ValueError):
        return {}


def _over(d) -> bool:
    """Past the relaxed rest bar (3 cm), a missing (NaN) drift included."""
    return d is None or not d < 0.03


def export_error(isaac_dir: Path) -> str:
    """The error the latest export ended on (its log, runner/logs/<name>/isaac_export.log, is appended to by every
    run: only the last run counts), or "". A Python exception, or a native assertion (SuperDex's "Expected: ...")."""
    log = isaac_dir.parents[2] / "runner" / "logs" / isaac_dir.parent.name / "isaac_export.log"
    try:
        lines = log.read_text(errors="replace").splitlines()
    except FileNotFoundError:
        return ""
    # the runner writes "=== <time> <command>" before each run (from 2026-11-04); older logs: what came last
    heads = [k for k, l in enumerate(lines) if l.startswith("=== ")]
    if heads:
        lines = lines[heads[-1]:]
    tb = max((k for k, l in enumerate(lines) if l.startswith("Traceback")), default=-1)
    native = max((k for k, l in enumerate(lines) if l.strip().startswith("Expected:")), default=-1)
    if native > tb:
        where = next((l.strip() for l in lines[native:native + 3] if l.strip().startswith("Location:")), "")
        return (f"native crash in the physics engine: {lines[native].strip()} {where} -- the scene builds in Python "
                "but the engine aborts on it; usually a degenerate or interpenetrating mesh/collider")[:500]
    if tb < 0:
        return ""
    tail = lines[tb:]
    errs = [l.strip() for l in tail if l and not l.startswith(" ") and ("Error" in l.split(":")[0] or "Exception" in l.split(":")[0])]
    if not errs:
        return ""
    where = [l.strip() for l in tail if l.strip().startswith('File "') and "/twins/" in l]
    return (errs[-1] + (f" (at {where[-1]})" if where else ""))[:500]


def classify(isaac_dir: Path) -> dict:
    """``{"class": "pass" | "local" | "scene_wide" | "no_export", "why": ..., report fields}`` for one export."""
    chk, grain = _load(isaac_dir / "isaac_check.json"), _load(isaac_dir / "grain_check.json")
    man = _load(isaac_dir / "manifest.json")
    escaped = man.get("escaped_bodies") or {}
    # An agent that never ran (API quota exhausted, 2026-11-04) leaves `ctl new`'s starter scene.py; nearly empty, it
    # passes the Isaac check, and the retry ladder then KEPT it over a real attempt and delivered it. Never a pass.
    twin = isaac_dir.parents[2] / "robosimstudio" / "examples" / "live" / "twins" / isaac_dir.parent.name / "scene.py"
    try:
        lines = sum(1 for line in twin.read_text(errors="replace").splitlines() if line.strip())
    except FileNotFoundError:
        lines = None
    if lines is not None and lines < 15:
        return {"class": "scene_wide", "why": f"no scene was built (scene.py has {lines} lines: the agent did not run)",
                "empty_scene": True, "tolerance": None, "n_bodies_over_rest_tol": None}
    out = {
        "tolerance": chk.get("tolerance"),
        "max_rest_drift_m": chk.get("max_rest_drift_m"),
        "max_rope_drift_m": chk.get("max_rope_drift_m"),
        "max_start_pose_error_m": chk.get("max_start_pose_error_m"),
        "n_bodies_measured": chk.get("n_bodies_measured"),
        "n_bodies_over_rest_tol": chk.get("n_bodies_over_rest_tol"),
        "n_escaped_in_settle": len(escaped),
        "grain_check_ok": grain.get("ok") if grain else None,
    }
    if not chk:
        err = export_error(isaac_dir)
        if err:
            # The scene did not build in the exporter (odd substeps, a USD asset both rigid and static, ...): a
            # 30-min repair told the error fixes most; before, these were never retried and the hour was lost
            # (4 of D's first 14 jobs, 2026-11-04).
            return {**out, "class": "local", "why": f"the export failed: {err}", "export_error": err}
        return {**out, "class": "no_export", "why": "no Isaac check report (the export or the check failed)"}
    if chk.get("error"):
        return {**out, "class": "scene_wide", "why": f"the Isaac check raised: {chk['error'][:300]}"}
    if chk.get("ok") and out["grain_check_ok"] is not False:
        return {**out, "class": "pass", "why": f"passed ({chk.get('tolerance')})"}
    # the bodies measured (older reports have only the stage's count)
    n = int(chk.get("n_bodies_measured") or chk.get("rigid_bodies_in_stage") or 0)
    bad = {f["body"] for f in chk.get("rest_failures") or []} | {f["body"] for f in chk.get("pose_failures") or []}
    bad |= set(escaped)
    if "n_bodies_over_rest_tol" not in chk:  # a report from before the counts existed: the worst five only
        bad |= {w["body"] for w in chk.get("worst_drift") or [] if _over(w.get("drift_m"))}
    deforms = chk.get("deformables") or []
    bad_def = [d for d in deforms if not d.get("finite") or (d.get("lowest_point_drop_m") or 0) >= 0.075
               or not (d.get("simulated") or d.get("fully_pinned"))]
    drift = max(float(chk.get("max_rest_drift_m") or 0), float(chk.get("max_rope_drift_m") or 0))
    reasons = []
    if not chk.get("finite", True):
        reasons.append("the state went non-finite")
    if chk.get("rigid_bodies_parsed_by_physx", 0) < chk.get("rigid_bodies_in_stage", 0):
        reasons.append("PhysX dropped bodies")
    if drift >= SCENE_WIDE_DRIFT_M:
        reasons.append(f"a body moved {drift:.2f} m")
    if len(bad) > max(LOCAL_MIN_BODIES, SCENE_WIDE_SHARE * max(n, 1)) or len(bad) > LOCAL_MAX_BODIES:
        reasons.append(f"{len(bad)} of {n} bodies failed")
    if (len(bad_def) >= 2 and len(bad_def) * 2 >= len(deforms)) or len(bad_def) > LOCAL_MAX_BODIES:
        reasons.append(f"{len(bad_def)} of {len(deforms)} deformables failed")
    if reasons:
        return {**out, "class": "scene_wide", "why": "; ".join(reasons), "bad_bodies": sorted(bad)[:50]}
    why = f"{len(bad)} of {n} bodies and {len(bad_def)} of {len(deforms)} deformables failed"
    if out["grain_check_ok"] is False and chk.get("ok"):
        why = "the grain heap failed its check"
    near = _near(chk)
    group = bool(bad) and len(near) >= GROUP_MIN_NEAR and len(near) >= 2 * len(bad)
    if group:
        # Still a repair (a fresh build of 019fe3dc's chainmail made it worse: 7 over instead of 1), but of the
        # whole group: the report lists every near body and says so.
        why = f"group settling: {len(bad)} bodies over the bar and {len(near)} more within 80% of it; {why}"
    return {**out, "class": "local", "why": why, "bad_bodies": sorted(bad)[:50], "group": group,
            "n_bodies_near_rest_tol": len(near)}


def rank(verdict: dict) -> tuple:
    """Smaller is better: which attempt to keep."""
    if verdict.get("empty_scene"):
        return (2, 9, 1, 10**6, 1e9)  # an empty scene is worse than any real attempt
    order = {"pass": 0, "local": 1, "scene_wide": 2, "no_export": 3}
    strict = 0 if verdict.get("tolerance") == "strict" else 1
    nbad = verdict.get("n_bodies_over_rest_tol")
    return (1 if verdict.get("guard_violations") else 0, order.get(verdict.get("class"), 4), strict,
            nbad if isinstance(nbad, int) else 10**6, float(verdict.get("max_rest_drift_m") or 1e9))


def failure_report(isaac_dir: Path) -> str:
    """What failed, in the words and numbers the repair agent needs: which thing, how far, which way to look."""
    if not (isaac_dir / "isaac_check.json").exists():
        err = export_error(isaac_dir)
        if err:
            return ("The export to Isaac failed before any check ran: the exporter builds scene.py in its own process "
                    f"(with `scene.build(control_mode=\"joint_position\")`, then settles it) and it raised:\n\n    {err}\n\n"
                    "Fix scene.py so it builds there too, change nothing else, and confirm with `./ctl check`. "
                    "Common causes: a physics arrangement's substeps must be even; a USD asset that declares a "
                    "rigid body cannot also be static=True (strip its physics or build it as an ArticulatedSpec "
                    "with fixed_base=True); a mesh or index computed from data that differs between runs.")
    chk, grain = _load(isaac_dir / "isaac_check.json"), _load(isaac_dir / "grain_check.json")
    man = _load(isaac_dir / "manifest.json")
    lines = []
    tol = "a rigid thing may drift 2 cm (3 cm at most), a rope or cable 5 cm, a deformable's lowest point drop 5 cm"
    lines.append(f"The check: 1.5 s in Isaac Sim (PhysX) from the exported start, nothing touched; {tol}; every "
                 "start pose within 5 mm of yours.")
    for b, m in (man.get("escaped_bodies") or {}).items():
        lines.append(f"- {b.split('/')[-1]}: thrown out of the scene ({m} m) in RoboSimStudio's OWN settle, before "
                     "export -- it starts overlapping or unsupported in your scene.py")
    rest = chk.get("rest_failures")
    if rest is None:  # an older report: its worst five, those over the bar
        rest = [w for w in chk.get("worst_drift") or [] if _over(w.get("drift_m"))]
    for f in rest:
        d = f.get("drift_m")
        lines.append(f"- {f['body'].split('/')[-1]} ({f['body']}): moved {d if d is not None else 'NaN'} m in 1.5 s")
    near = _near(chk)
    if rest and len(near) >= GROUP_MIN_NEAR and len(near) >= 2 * len(rest):
        lines.append(f"\nThis is a GROUP SETTLING, not one bad body: besides the {len(rest)} over the bar, these "
                     f"{len(near)} moved nearly as far (within 80% of the bar). Fixing only the ones above moves the "
                     "failure to the next one (an earlier repair of this kind failed that way). Stabilise the whole "
                     "group: find what they rest on and against, settle the pile or row as a whole (lower and seat "
                     "every piece on its support, open the gaps so pieces do not lean on each other, give thin "
                     "curved pieces a stable contact shape), then check every piece listed here, not only the first:")
        for f in near[:60]:
            lines.append(f"  - {f['body'].split('/')[-1]}: moved {f['drift_m']} m")
    for f in chk.get("pose_failures") or []:
        lines.append(f"- {f['body'].split('/')[-1]}: started {f['err_m']} m from where the scene put it")
    for d in chk.get("deformables") or []:
        drop = d.get("lowest_point_drop_m")
        if not d.get("finite") or (drop or 0) >= 0.05 or not (d.get("simulated") or d.get("fully_pinned")):
            lines.append(f"- {d['prim'].split('/')[-1]}: lowest point dropped {drop} m"
                         + ("" if d.get("finite") else ", went non-finite")
                         + ("" if d.get("simulated") or d.get("fully_pinned") else ", never moved (not simulated)"))
    if grain and grain.get("ok") is False:
        lines.append(f"- grains: {json.dumps({k: v for k, v in grain.items() if k not in ('stage',)})[:600]}")
    if chk.get("error"):
        lines.append(f"- the check raised: {chk['error'][:400]}")
    return "\n".join(lines)


REPAIR_PROMPT = """REPAIR SESSION. This twin was built in an earlier session and delivered, then exported to Isaac Sim, \
where it FAILED the physics check: left alone, things moved that should have stayed at rest. Your job now is to \
fix exactly that, in place. The scene's layout and look are right; keep them.

What failed:
{report}

Classification: a local failure ({why}).

Start: `./ctl status --wait`, read REPORT.md, scene.py and task.json, then look at each failing thing above in \
scene.py. Typical causes: a thing placed overlapping another or its support (penetration pushes it out), a thing \
placed in the air or on an edge with its centre of mass off the support, a thin thing on a mesh support, a round \
thing on a slope, a pile packed tighter than its shapes allow, a deformable starting inside or under something.

Verify with `./ctl check --camera <name> --steps 100 --object <each failing thing>` and keep going until its \
penetration, rest and finite_after lines PASS for them (and the scene still passes `compare`).

RULES -- a repair that breaks one is thrown away, whatever the check says, and these are verified automatically:
1. Do not freeze anything. A thing that was free stays free: no `fixed=True`, no static, no kinematic, no welding \
it to its support, no huge mass, damping or friction to pin it in place.
2. Do not rename, merge or shrink-to-nothing anything. Removing is allowed only for background clutter (user rule \
2026-11-06): a thing not named in task.json or in any mechanism, never touched in the clip, at most 10% of the \
things, and only after moving/re-seating/re-spacing it failed. Name each removed thing and why in "## Repair".
3. Do not change what a thing is made of (a cloth stays cloth, a rope a rope) to dodge the check. Softening a \
material (stiffness, Young's modulus, bend stiffness) is allowed only as a last resort, by at most 3x from this \
build's value, keeping a realistic value for that material, never on a task or mechanism part (break, crack, seal \
or snap forces, or the thing the task is about); write the old and new value and why in "## Repair".
4. Fix the cause: move it so it rests on its support without overlap, re-seat it, re-stack the pile, give it \
the right contact shape. A thing may move a few millimetres to centimetres from where it was, no more than the \
clip allows.
5. Stay inside this folder. Update REPORT.md with a short "## Repair" section: what failed, the cause, the fix.

Time: until {deadline} (about {minutes} minutes); check with `date`. When the check passes and REPORT.md is \
updated, stop.

The original batch instructions follow, for reference (the deliverables and rules there still hold):

"""


def body_kinds(stage: Path, py: str, env: dict) -> dict:
    """``{prim path: "dynamic" | "kinematic" | "static" | "deformable"}`` under /root/Objects and /root/Deformables,
    read in a child process (usd-core's parser is not safe to run in the runner's threads)."""
    import subprocess

    code = r"""
import json, sys
from pxr import Usd, UsdPhysics
s = Usd.Stage.Open(sys.argv[1]); out = {}
for p in s.Traverse():
    path = str(p.GetPath())
    if not (path.startswith("/root/Objects/") or path.startswith("/root/Deformables/")) or path.count("/") != 3:
        continue
    names = set(p.GetAppliedSchemas())
    if any("Deformable" in n for n in names) or path.startswith("/root/Deformables/"):
        out[path] = "deformable"
    elif p.HasAPI(UsdPhysics.RigidBodyAPI):
        rb = UsdPhysics.RigidBodyAPI(p)
        on = rb.GetRigidBodyEnabledAttr().Get()
        out[path] = "kinematic" if rb.GetKinematicEnabledAttr().Get() else ("dynamic" if on is not False else "static")
    else:
        out[path] = "static"
print(json.dumps(out))
"""
    env = dict(env, PXR_WORK_THREAD_LIMIT="1")
    for _ in range(3):  # the parser crashes now and then; a crash is not an answer
        p = subprocess.run([py, "-c", code, str(stage)], capture_output=True, text=True, env=env, timeout=600)
        if p.returncode == 0:
            try:
                return json.loads(p.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                pass
    return {}


def guard(before: dict, after: dict, man_before: dict, man_after: dict, twin=None, changes: list | None = None,
          allow_rigid=None) -> list[str]:
    """Rule breaks of a repair: things removed, free things frozen, deformables made rigid, materials softened.
    Since 2026-11-06 (user rule) a repair may remove background clutter (not named in task.json or a mechanism,
    <= 10% of the things, named in REPORT.md "## Repair") and soften a cloth by <= 3x (noted there); those go to
    ``changes`` instead of breaking the rules. Without ``twin`` the old strict rule applies."""
    if not before or not after:
        return []  # cannot tell; the gates decide
    out = []
    note, protected = "", set()
    if twin is not None:
        from pathlib import Path as _P
        t = _P(twin)
        try:
            rep = (t / "REPORT.md").read_text(errors="replace")
            note = rep[rep.find("## Repair"):].lower() if "## Repair" in rep else ""
        except Exception:
            pass
        try:
            protected |= set(re.findall(r"['\"]([A-Za-z_]\w*)['\"]", (t / "task.json").read_text(errors="replace")))
            src = (t / "scene.py").read_text(errors="replace")
            for m in re.finditer(r"rss\.(snap|join|screw|seal|stick|plug|button|switch|latch)\(([^)]*)\)", src, re.S):
                protected |= set(re.findall(r"['\"]([A-Za-z_][\w{}]*)(?:/[^'\"]*)?['\"]", m.group(2)))
        except Exception:
            pass
    # 2026-11-07 (user-approved): the eval object checklist named these entities "rigid built soft"; a repair that
    # makes them rigid (or replaces their soft pieces with a rigid body) does what was asked, not a rule break.
    allow = {a for a in (allow_rigid or ()) if a}
    def _allowed(p):
        return any(f"/{a}/" in p + "/" or p.endswith(f"/{a}") for a in allow)
    if allow:
        conv = [p for p, k in before.items() if k == "deformable" and _allowed(p) and after.get(p) != "deformable"]
        if conv and changes is not None:
            changes.append(f"made rigid as the object checklist asked: {', '.join(sorted(allow))} ({len(conv)} soft pieces)")
        before = {p: k for p, k in before.items() if not (k == "deformable" and _allowed(p))}
    objs_b = set(man_before.get("objects") or [])
    gone = sorted(g for g in objs_b - set(man_after.get("objects") or []) if g not in allow)
    n_free = sum(k in ("dynamic", "deformable") for k in before.values()) or 1
    lost_free = [p for p, k in before.items() if after.get(p) is None and k in ("dynamic", "deformable")]
    ok_remove = (twin is not None and not [g for g in gone if g in protected]
                 and len(gone) <= 0.10 * max(len(objs_b), 1) and len(lost_free) <= 0.10 * n_free
                 and any(w in note for w in ("remov", "delet", "dropped")))
    if gone:
        if ok_remove:
            if changes is not None: changes.append(f"removed clutter: {', '.join(gone[:10])}")
        else:
            out.append(f"removed things: {', '.join(gone[:10])}")
    for path, kind in before.items():
        new = after.get(path)
        if new is None:
            if kind in ("dynamic", "deformable") and not ok_remove:
                out.append(f"removed {path}")
        elif kind == "dynamic" and new != "dynamic":
            out.append(f"froze {path} ({new})")
        elif kind == "deformable" and new != "deformable":
            out.append(f"made {path} {new}")
    cb, ca = man_before.get("cloth") or {}, man_after.get("cloth") or {}
    for path, b in cb.items():
        a = ca.get(path)
        if not isinstance(a, dict) or not isinstance(b, dict):
            continue
        for key in ("youngsModulus", "surfaceBendStiffness"):
            vb, va = (b.get("written") or {}).get(key), (a.get("written") or {}).get(key)
            if not vb or not va or va >= vb * (1 - 1e-9):
                continue
            f = vb / va
            if f > 3.0 or twin is None or not any(w in note for w in ("soften", "softer", "stiffness", "stiffer")):
                out.append(f"softened {path} {key} {f:.2g}x" + (" (> 3x)" if f > 3.0 else " (not noted in ## Repair)"))
            elif changes is not None:
                changes.append(f"softened {path} {key} {f:.2g}x")
    return out
