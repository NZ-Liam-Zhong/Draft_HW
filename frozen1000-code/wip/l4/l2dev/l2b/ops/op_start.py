"""Build the start state for one operation (level2op) from the scene's Level 1 goal.json.

    <rss venv python> op_start.py TWIN BUNDLE K GOAL_JSON --out start_goal.json
        [--l2a DOAB_DIR] [--done j,j,...] [--stage NAME=x,y,z,qx,qy,qz,qw --shown-by J]

Rules (also in level2/README.md):
* The objects (and mechanisms) of operation K keep their START pose/state -- nothing of K is pre-done.
* Every OTHER operation counted as already done gets its Level 1 goal poses / mechanism states / joint values.
  "Done" = the operations BEFORE K in the scene's L2a operations.json order (the agent's physical order), else
  the groups whose first check index is lower than K's; --done overrides (a list of group indices).
* Staging one of K's objects next to its target (e.g. a screw at the hole mouth, unthreaded) is allowed ONLY if
  picking/placing that kind of object was shown elsewhere in the scene: --shown-by J must name a group that passes
  in the scene's best valid L2a run (checked here), and J != K.
* A body the start state moves takes its mechanism along: that mechanism gets its L1 goal state, else its unmated
  state (screw loose, snap separate ...), so no weld/thread is left stretched across the move.
* --settle-check: a 1 s no-motion probe in Isaac (grippers parked); exit 1 with "START STATE REFUSED" if any body
  moves > 30 mm or a joint breaks (<= 30 mm is allowed and recorded as start_drift_mm) -- no agent session is spent on a broken start.
Writes the goal-format JSON plus "_meta" (what was applied and why)."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import l2op_common as C  # noqa: E402


def names_of(g, task):
    out = set()
    for i in g:
        a = (task[i].get("args") or {})
        if isinstance(a.get("a"), str):
            out.add(a["a"])
        if isinstance(a.get("joint"), str):
            out.add(a["joint"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("twin"); ap.add_argument("bundle"); ap.add_argument("k", type=int); ap.add_argument("goal")
    ap.add_argument("--out", required=True); ap.add_argument("--l2a", default=None)
    ap.add_argument("--done", default=None); ap.add_argument("--stage", action="append", default=[])
    ap.add_argument("--shown-by", type=int, default=None)
    ap.add_argument("--no-fallback", action="store_true", help="do not retry with nothing pre-done")
    ap.add_argument("--settle-check", action="store_true",
                    help="apply the start state in Isaac; refuse (exit 1) if a body moves > 30 mm in 1 s or a joint breaks")
    a = ap.parse_args(argv)
    gs, task = C.groups(a.twin, a.bundle)
    if not 0 <= a.k < len(gs):
        sys.exit(f"group {a.k} out of range (0..{len(gs) - 1})")
    goal = json.loads(Path(a.goal).read_text())
    meta = {"group": a.k, "checks": gs[a.k], "operation": C.describe(gs[a.k], task), "groups_total": len(gs)}
    # which operations count as done
    if a.done is not None:
        done = [int(x) for x in a.done.split(",") if x.strip()]
        meta["done_rule"] = "--done"
    else:
        order = None
        ops_file = Path(a.l2a) / "operations.json" if a.l2a else None
        if ops_file and ops_file.exists():
            try:
                ops = json.loads(ops_file.read_text())["operations"]
                pos = {}
                for n, op in enumerate(ops):
                    for i in op.get("checks", []):
                        pos[i] = n
                order = [min((pos.get(i, 10 ** 6) for i in g), default=10 ** 6) for g in gs]
                meta["done_rule"] = "operations before K in the L2a operations.json order"
            except Exception:  # noqa: BLE001
                order = None
        if order is None:
            order = [min(g) for g in gs]
            meta["done_rule"] = "groups whose first check index is lower than K's"
        done = [j for j in range(len(gs)) if j != a.k and order[j] < order[a.k]]
    done = [j for j in done if j != a.k]
    mine = names_of(gs[a.k], task)
    # physical order: if K changes a mechanism (unscrew the nut), operations that move a part of that assembly (pull
    # the bolt through that nut) come AFTER it, so they are not counted as done
    man0 = json.loads((Path(a.bundle) / "manifest.json").read_text())
    base = lambda x: str(x).rstrip("/").rsplit("/", 1)[-1]
    own_bodies = {base(b) for d in man0.get("mechanisms") or [] if d.get("name") in mine for b in d.get("bodies") or []}
    assembly = set(own_bodies)
    for d in man0.get("mechanisms") or []:
        bs = {base(b) for b in d.get("bodies") or []}
        if bs & own_bodies:
            assembly |= bs
    after = [j for j in done if names_of(gs[j], task) & assembly]
    if after:
        meta["not_done_because_after_K"] = {j: sorted(names_of(gs[j], task) & assembly) for j in after}
        done = [j for j in done if j not in after]
    want = set().union(*[names_of(gs[j], task) for j in done]) if done else set()
    want -= mine
    out = {"poses": {}, "joints": {}, "mechanisms": {}}
    for sec in out:
        for name, v in (goal.get(sec) or {}).items():
            if name in want:
                out[sec][name] = v
    # staging one of K's objects: only if picking/placing was shown elsewhere in the scene
    staged = {}
    if a.stage:
        if a.shown_by is None or a.shown_by == a.k:
            sys.exit("--stage needs --shown-by J (another group that passes in the best valid L2a run)")
        best, shown = C.best_valid(C.l2a_runs(a.l2a), gs) if a.l2a else (None, set())
        if a.shown_by not in shown:
            sys.exit(f"--shown-by {a.shown_by}: that group does not pass in the best valid L2a run ({best})")
        for s in a.stage:
            name, vals = s.split("=", 1)
            if name not in mine:
                sys.exit(f"--stage {name}: not an object of operation {a.k} ({sorted(mine)})")
            v = [float(x) for x in vals.split(",")]
            if len(v) != 7:
                sys.exit("--stage NAME=x,y,z,qx,qy,qz,qw")
            out["poses"][name] = v
            staged[name] = v
        meta["staged"] = {"objects": staged, "shown_by_group": a.shown_by, "shown_by_run": best}
    # mechanisms and moved bodies (fixed point over chains):
    # * operation K's OWN mechanisms keep their start state and both their bodies stay at the start pose (a done
    #   group cannot have moved a part that K still has to unscrew/unlatch);
    # * if the L1 goal gives the mechanism's state, it is applied; a JOINED goal state carries the unmoved dynamic
    #   mate along rigidly (mated assembly), unless that mate is one of K's objects (then the move is dropped);
    # * no goal state: a mechanism joined at the start carries its unmoved dynamic mate along (not one of K's objects),
    #   else it goes to its unmated state (screw loose, snap separate ...).
    man = json.loads((Path(a.bundle) / "manifest.json").read_text())
    start = {str(p).rstrip("/").rsplit("/", 1)[-1]: v for p, v in (man.get("body_poses_xyz_xyzw") or {}).items()}
    gm = goal.get("mechanisms") or {}
    linked, carried, kept = {}, {}, {}
    decided = set()

    def joined(d, st):
        return bool(((d.get("states") or {}).get(st) or {}).get("joints"))

    def carry(other, mover, nm, st):
        p0, q0 = start[mover][:3], start[mover][3:7]
        p1, q1 = out["poses"][mover][:3], out["poses"][mover][3:7]
        dq = _qmul(q1, _conj(q0))
        po, qo = start[other][:3], start[other][3:7]
        out["poses"][other] = [x + y for x, y in zip(p1, _rot(dq, [u - v for u, v in zip(po, p0)]))] + list(_qmul(dq, qo))
        carried[other] = {"with": mover, "mechanism": nm, "state": st}

    mechs = [d for d in man.get("mechanisms") or [] if d.get("name")]
    for d in mechs:  # K's own mechanisms: bodies stay at start
        if d["name"] in mine:
            for x in (d.get("bodies") or []):
                bn = str(x).rstrip("/").rsplit("/", 1)[-1]
                if bn in out["poses"] and bn not in staged:
                    kept[bn] = f"part of operation {a.k}'s own mechanism {d['name']}"
                    out["poses"].pop(bn)
    for _ in range(6):
        changed = False
        for d in mechs:
            nm = d["name"]
            if nm in mine or nm in decided:
                continue
            bodies = [str(x).rstrip("/").rsplit("/", 1)[-1] for x in (d.get("bodies") or [])]
            moved = [x for x in bodies if x in out["poses"]]
            if not moved:
                continue
            decided.add(nm)
            changed = True
            still = [x for x in bodies if x not in out["poses"]]
            if nm in gm:
                st, src = gm[nm], "L1 goal"
            elif not still:
                st, src = free_state(d), "unmated state (both moved, no goal state)"
            elif joined(d, d.get("initial_state")):
                st, src = d.get("initial_state"), "start state kept (carried)"
            else:
                st, src = None, ""
            if still and st and joined(d, st):
                other = still[0]
                if other in mine:  # K's object stays at its start, so its mate does not move either
                    for m in moved:
                        if m not in staged and m in out["poses"]:
                            kept[m] = f"mated to {other} (operation {a.k}) by {nm} ({st}); not moved"
                            out["poses"].pop(m)
                            changed = True
                    continue
                a_body, b_body = (bodies + [None, None])[:2]
                if other in start and moved[0] in start and other == b_body and moved[0] == a_body:
                    # the holder (A: frame, drive, nut) moved: its seated part (B: screw, bolt) goes along, mated
                    if other not in carried:
                        carry(other, moved[0], nm, st)
                        changed = True
                elif nm not in gm:  # the part moved away from its holder (or a fixed mate), no goal state
                    st, src = free_state(d), "unmated state (moved away from its mate)"
                # (fixed mate + joined goal state: the goal pose is already the mated pose)
            elif (still and still[0] in start and moved[0] in start and still[0] not in mine
                  and len(bodies) > 1 and still[0] == bodies[1] and moved[0] == bodies[0]):
                # unjoined (loose / separate) but still threaded through or resting in the moved part, e.g. a loose
                # screw in a frame that is moved away: it goes along (else it is left hanging in mid-air and falls)
                if still[0] not in carried:
                    carry(still[0], moved[0], nm, st)
                    carried[still[0]]["why"] = "part sitting in the moved holder"
                    if joined(d, d.get("initial_state")):
                        # a loose screw in a moved holder slides out and falls: keep it seated in the holder (its
                        # own loosening is another operation, not judged here)
                        st, src = d.get("initial_state"), "start state kept (part carried in its moved holder)"
            if st and out["mechanisms"].get(nm) != st and moved and moved[0] in out["poses"]:
                out["mechanisms"][nm] = st
                linked[nm] = {"state": st, "from": src}
                changed = True
        if not changed:
            break
    # contents of an unmoved container: a done operation put X into body Y (containment X -> Y), but Y itself stays
    # at its start pose (Y is K's object, or a later operation moves it). X's L1 goal pose is inside Y's GOAL pose,
    # i.e. where Y is not: X goes into Y where Y is now (Y's start pose, same pose relative to Y as in the L1 goal).
    # Without this, X was left at Y's goal spot (GX011061 g1: the cup stood alone in the carton slot that the product
    # box -- the cup's container -- had to be lowered into).
    inbox = {}
    ti = {}
    fullp = {str(p): v for p, v in (man.get("body_poses_xyz_xyzw") or {}).items()}

    def start_of(nm):  # scene name -> start pose: a body of that name, else its first exported body (pose_map)
        if nm in start:
            return start[nm]
        if not ti:  # the evaluator's name map (twin_info pose_map; doab_eval caches it in the twin for the run)
            try:
                sys.path.insert(0, str(Path(__file__).resolve().parent / "isaac_doab"))
                import doab_eval as _de
                ti.update(_de.load_twin_info(Path(a.twin), bundle=Path(a.bundle)) or {})
            except Exception as exc:  # noqa: BLE001
                ti["_error"] = f"{type(exc).__name__}: {exc}"[:300]
                meta["contents_name_map_error"] = ti["_error"]
        for pth in (ti.get("pose_map") or {}).get(nm) or []:
            if str(pth) in fullp:
                return fullp[str(pth)]
        return None

    for j in done:
        for i in gs[j]:
            c = task[i]
            ca = c.get("args") or {}
            x, y = ca.get("a"), ca.get("b")
            if (c.get("measure") != "containment" or not isinstance(x, str) or not isinstance(y, str)
                    or x not in out["poses"] or x in staged or x in carried or y in out["poses"]
                    or start_of(y) is None or y not in (goal.get("poses") or {})):
                continue
            pg, qg = goal["poses"][y][:3], goal["poses"][y][3:7]
            ps, qs = start_of(y)[:3], start_of(y)[3:7]
            dq = _qmul(qs, _conj(qg))
            px, qx = out["poses"][x][:3], out["poses"][x][3:7]
            out["poses"][x] = ([s + r for s, r in zip(ps, _rot(dq, [u - v for u, v in zip(px, pg)]))]
                               + list(_qmul(dq, qx)))
            inbox[x] = {"in": y, "check": i, "how": "L1 goal pose relative to its container, container at start"}
    # screw carriers: the exporter's thread carrier hangs on body A (bodies[0]) by an always-on slide joint. When A
    # moves, its carrier must move with it (the L1 goal's carrier pose if A is at its goal pose, else A's rigid
    # delta) -- a carrier left behind stretches the slide and flings A (Video_f72a central_nut, 1.7 m).
    full = {str(p): v for p, v in (man.get("body_poses_xyz_xyzw") or {}).items()}
    for d in mechs:
        car = ((d.get("params") or {}).get("carrier") or {}).get("body")
        bodies = [str(x) for x in (d.get("bodies") or [])]
        if not car or not bodies:
            continue
        an = bodies[0].rstrip("/").rsplit("/", 1)[-1]
        if car not in full:  # carriers are not always in the manifest's body poses: read the stage
            try:
                from pxr import Usd, UsdGeom
                if "_stage" not in globals():
                    globals()["_stage"] = Usd.Stage.Open(str(Path(a.bundle) / man.get("stage", "scene.usda")))
                m = UsdGeom.Xformable(globals()["_stage"].GetPrimAtPath(car)).ComputeLocalToWorldTransform(0)
                t, q = m.ExtractTranslation(), m.ExtractRotationQuat()
                full[car] = [t[0], t[1], t[2], *q.GetImaginary(), q.GetReal()]
            except Exception:  # noqa: BLE001
                continue
        if an not in out["poses"] or car in out["poses"] or an not in start:
            continue
        gp = (goal.get("poses") or {}).get(an)
        if gp is not None and car in (goal.get("poses") or {}) and list(out["poses"][an]) == list(gp):
            out["poses"][car] = goal["poses"][car]
            carried[car] = {"with": an, "mechanism": d["name"], "how": "L1 goal carrier pose"}
        else:
            p0, q0 = start[an][:3], start[an][3:7]
            p1, q1 = out["poses"][an][:3], out["poses"][an][3:7]
            dq = _qmul(q1, _conj(q0))
            po, qo = full[car][:3], full[car][3:7]
            out["poses"][car] = [x + y for x, y in zip(p1, _rot(dq, [u - v for u, v in zip(po, p0)]))] + list(_qmul(dq, qo))
            carried[car] = {"with": an, "mechanism": d["name"], "how": "rigid with its body A"}
    meta.update(done_groups=done, applied={k: sorted(v) for k, v in out.items()}, kept_at_start=sorted(mine),
                mechanisms_of_moved_bodies=linked, carried_with_mates=carried, kept_at_start_mated=kept)
    if inbox:
        meta["contents_of_unmoved_containers"] = inbox
    out["_meta"] = meta
    Path(a.out).write_text(json.dumps(out, indent=1))
    if a.settle_check:
        ok, info = settle_check(a.bundle, a.twin, a.out)
        if not ok and not info.get("hard_breaks") and info.get("final_poses"):
            # settled start: done-operation objects that came to rest elsewhere (a loose part sliding out, a goal
            # pose a little in the air) start where the probe left them -- unless one of K's objects moved
            fp = info["final_poses"]
            movers = [n for n, v in (info.get("moved_all") or {}).items() if v > 0.03]
            if movers and not (set(movers) & mine):
                for n in movers:
                    if n in fp:
                        out["poses"][n] = list(fp[n][0]) + list(fp[n][1])
                for nm, st in (info.get("mechanism_states_end") or {}).items():
                    if nm not in mine and st:
                        out["mechanisms"][nm] = st
                meta["settled_from_probe"] = {"bodies": movers, "first_probe": {k: info.get(k) for k in
                                              ("reason", "start_drift_mm", "broken_joints")}}
                out["_meta"] = meta
                Path(a.out).write_text(json.dumps(out, indent=1))
                ok, info = settle_check(a.bundle, a.twin, a.out)
        for k in ("final_poses", "moved_all", "mechanism_states_end"):
            info.pop(k, None)
        meta["settle_check"] = info
        out["_meta"] = meta
        Path(a.out).write_text(json.dumps(out, indent=1))
        if not ok and done and not a.no_fallback:
            # the done-set start is not physically stable (e.g. a structure whose fasteners are all out collapses):
            # fall back to the scene's own start (nothing pre-done), which is always consistent
            import subprocess
            argv2 = [x for x in (argv or sys.argv[1:])]
            if "--done" in argv2:
                i = argv2.index("--done"); del argv2[i:i + 2]
            r2 = subprocess.run([sys.executable, __file__, *argv2, "--done", "", "--no-fallback"], capture_output=True, text=True)
            try:
                m2 = json.loads(Path(a.out).read_text())
                m2["_meta"]["fallback_from"] = {"done_groups": done, "reason": info.get("reason")}
                Path(a.out).write_text(json.dumps(m2, indent=1))
            except Exception:  # noqa: BLE001
                pass
            sys.stdout.write(r2.stdout)
            if r2.returncode != 0:
                sys.exit(f"START STATE REFUSED (also with nothing pre-done): {r2.stderr.strip()[-300:]}")
            return
        if not ok:
            print(json.dumps(meta))
            sys.exit(f"START STATE REFUSED: {info.get('reason')}")
    print(json.dumps(meta))


def _qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


def _conj(q):
    return (-q[0], -q[1], -q[2], q[3])


def _rot(q, v):
    return _qmul(_qmul(q, (v[0], v[1], v[2], 0.0)), _conj(q))[:3]


def free_state(d):
    """A mechanism's unmated state: screw 'loose', else the break's to_state, else a state with no joints."""
    st = d.get("states") or {}
    if d.get("type") == "screw" and "loose" in st:
        return "loose"
    to = (d.get("break") or {}).get("to_state")
    if to in st:
        return to
    return next((s for s, info in st.items() if not (info or {}).get("joints")), None)


def settle_check(bundle, twin, start_file, seconds=1.0, max_move=0.03):
    """Apply the start state in Isaac with the grippers parked, step `seconds`, refuse if any body moves more than
    `max_move` m, a joint breaks, or the run errors (a no-motion probe)."""
    import subprocess
    import tempfile
    tmp = Path(tempfile.mkdtemp(prefix="opstart_"))
    (tmp / "probe.py").write_text(f"world.wait({seconds})\n")
    cmd = [str(Path.home() / "rss" / "isaac" / "bin" / "python"), str(Path.home() / "rss" / "isaac_doab" / "level2" / "level2.py"),
           "--bundle", str(bundle), "--twin", str(twin), "--start-state", str(start_file), "--routine", str(tmp / "probe.py"),
           "--out", str(tmp / "run"), "--no-checks", "--settle", "0.05", "--max-seconds", "30"]
    env = dict(__import__("os").environ, OMNI_KIT_ACCEPT_EULA="YES")
    r = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=1800)
    info = {"probe_dir": str(tmp)}
    try:
        log = json.loads((tmp / "run" / "level2_log.json").read_text())
        res = json.loads((tmp / "run" / "level2_result.json").read_text())
    except Exception:  # noqa: BLE001
        info["reason"] = "probe run failed: " + (r.stdout + r.stderr)[-600:]
        return False, info
    moved = sorted(((v, k) for k, v in (log.get("moved_m") or {}).items() if isinstance(v, (int, float))), reverse=True)
    breaks = res.get("joint_breaks") or []
    disj = (r.stdout + r.stderr).count("disjointed body transforms")
    info.update(max_move_m=moved[0][0] if moved else 0.0, start_drift_mm=round(1000 * (moved[0][0] if moved else 0.0), 1), worst=[(k, v) for v, k in moved[:5]],
                joint_breaks=breaks[:10], disjointed_joint_warnings=disj, error=log.get("error", "")[-300:])
    bad = []
    if log.get("error"):
        bad.append("probe errored")
    if moved and moved[0][0] > max_move:
        bad.append(f"{moved[0][1]} moved {moved[0][0]:.3f} m in a {seconds} s no-motion probe "
                   f"(limit {max_move} m; worst: {', '.join(k for v, k in moved[:3])})")
    broken = sorted({str(b.get("joint")) for b in breaks})
    hard = [j for j in broken if "/root/Mechanisms/" not in j]  # a mechanism weld cracking is handled by the runtime
    info["broken_joints"] = broken
    info["hard_breaks"] = hard
    info["final_poses"] = log.get("final_poses") or {}
    info["moved_all"] = {k: v for k, v in (log.get("moved_m") or {}).items() if isinstance(v, (int, float))}
    info["mechanism_states_end"] = {n: m.get("state") for n, m in
                                    ((log.get("mechanisms_end") or {}).get("mechanisms") or {}).items()}
    if hard:
        bad.append(f"{len(hard)} non-mechanism joint(s) broke: {', '.join(hard[:3])}")
    info["reason"] = "; ".join(bad) if bad else "ok"
    return not bad, info


if __name__ == "__main__":
    main()
