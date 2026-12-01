"""L1 RE-SCORE SERVICE orchestrator, v2 (2026-11-13, coordinator decision): ONE long-lived nohup process on the laptop
that does only ssh/file I/O (as feeder3 did). The VMs have no ssh keys to each other, so launches must come from here.
Replaces l1rs/svc.py (VM) + the shim loop; reuses shim.py (staging, release-log tail) and svc.py (result rules).
  - every 5 min: running check on each VM, collect results, launch into free slots.
  - every 12 min: release log (one stat + one tail read), stage new IDs (<=3 uploads), deploy ledger.
VM order l4e -> l4d -> l4b -> l4 (16-core l4/l4b capped at 2). Caps = l1x caps (L1 sessions, all dq/el1job). eval packages only
on l4e/l4d (pt_el1job). Never l4f/l4j/l4h/l4m/l4i/l4k. Bucket ops run on BVM over ssh.
Rules (svc.py): results count only if Isaac wrote a level1_result after launch; infra/no-Isaac -> 1 retry (60 min) -> INFRA FAIL;
GOAL INVALID parsed first; a scene another process on that VM is using is not launched there; carried fresh L1 (VERIFY md5
match + L1_after) is not re-run. STOP file: l1rs/STOP."""
import json, shlex, subprocess, sys, time
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
import shim, svc

VMS = {
       # ops 2026-11-14 (user-approved item 8): Spot runners rss-pool-s1..s6 (l4 image, vm_sync'd to live md5s), 2 L1 / 3 all each.
       # Spot VMs can be preempted/auto-stopped: unreachable -> no PROBLEM line; after 3 unreachable polls their runs are
       # released (normal GRACE -> 1 retry elsewhere). Backup before this change: orch.py.bak_spot.
       "rss-pool-s1": ("asia-southeast1-a", 3, 4), "rss-pool-s2": ("asia-southeast1-a", 3, 4), "rss-pool-s3": ("asia-southeast1-b", 3, 4),
       "rss-pool-s4": ("asia-southeast1-b", 3, 4), "rss-pool-s5": ("asia-southeast1-c", 3, 4), "rss-pool-s6": ("asia-southeast1-c", 3, 4),
       # ops 2026-11-14 23:5xZ (user-approved): Spot cap 6 -> 12; same caps. Backup: orch.py.bak_spot12.
       "rss-pool-s7": ("asia-southeast1-a", 3, 4), "rss-pool-s8": ("asia-southeast1-b", 3, 4), "rss-pool-s9": ("asia-southeast1-c", 3, 4),
       "rss-pool-s10": ("asia-southeast1-a", 3, 4), "rss-pool-s11": ("asia-southeast1-b", 3, 4), "rss-pool-s12": ("asia-southeast1-c", 3, 4),
       "rss-pool-s13": ("asia-southeast1-a", 3, 4), "rss-pool-s14": ("asia-southeast1-b", 3, 4), "rss-pool-s15": ("asia-southeast1-c", 3, 4),
       "rss-pool-s16": ("asia-southeast1-a", 3, 4),
       # coordinator 2026-11-15 (l4e load 59-82/32): l4e/l4d capped at 2 concurrent (L1 2 / all 2) and moved after the 16 Spot runners
       # (dict order = preference; eval packages still go only to l4e/l4d). Backup: orch.py.bak_capl4ed.
       "rss-fix-l4e": ("asia-southeast1-c", 2, 2), "rss-fix-l4d": ("asia-southeast1-c", 2, 2),   # ops 2026-11-15: Spot 12 -> 16 (created by coordinator); backup orch.py.bak_spot16
       "rss-fix-l4f": ("asia-southeast1-c", 2, 3),
       "rss-fix-l4b": ("asia-southeast1-a", 2, 4)}  # 2026-11-17 freeze: rss-fix-l4 / l4k stopped, removed (.bak_freezevms)  # (zone, L1 cap, all cap); order = preference (coordinator: bulk on l4e/l4d; 16-core l4/l4b max 2)
EVAL_VMS = ("rss-fix-l4e", "rss-fix-l4d")
BVM = "rss-fix-l4e"
ST = D / "orch_state.json"
log = shim.log
svc.log = shim.log


def host(vm): return f"{vm}.{VMS[vm][0]}.domino-514406"


def rsh(vm, cmd, t=120, inp=None):
    if not isinstance(cmd, str): cmd = shlex.join(cmd)
    try:
        r = subprocess.run(["timeout", str(t), "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", host(vm), cmd],
                           input=inp, capture_output=True, text=True, timeout=t + 10)
        return r.returncode, r.stdout
    except Exception as e:
        return 1, str(e)


def on(vm, envs=""):
    if envs:  # per-row env (inject col 3): prefix the dqq / pt_el1job launch; dq.py base_env copies os.environ to the agent
        svc.sh = lambda c, t=120, inp=None: rsh(vm, c, t, inp.replace("(setsid nohup ", f"(setsid nohup env {envs} ") if inp else inp)
    else:
        svc.sh = lambda c, t=120, inp=None: rsh(vm, c, t, inp)


INJ_OPTS = {}  # sid -> {"env": "K=V K=V", "minutes": int} from inject.tsv column 3 ("env:K=V K=V;minutes:100")


def parse_opts(s):
    o = {}
    for part in (s or "").split(";"):
        k, _, v = part.partition(":")
        k = k.strip()
        if k == "env":
            kv = [x for x in v.split() if "=" in x and x.split("=", 1)[0].replace("_", "").isalnum()]
            if kv: o["env"] = " ".join(kv)
        elif k == "minutes" and v.strip().isdigit():
            o["minutes"] = int(v.strip())
        elif k == "agent":  # ops 2026-11-15: force the LLM agent path even when a released goal exists
            o["agent"] = True
    return o


class State(svc.S):
    def __init__(s):
        d = json.loads(ST.read_text())
        s.__dict__.update(d); s.ledger = set(d["ledger"]); s.first = False; s.msgs = []

    def save(s):
        d = {k: v for k, v in s.__dict__.items() if k not in ("msgs", "first")}; d["ledger"] = sorted(s.ledger)
        ST.with_suffix(".tmp").write_text(json.dumps(d)); ST.with_suffix(".tmp").replace(ST)

    def emit(s, **k):
        s.out_n += 1; k["n"] = s.out_n; k["utc"] = svc.utc(time.time()); s.msgs.append(k)
        with open(D / "outbox.jsonl", "a") as f: f.write(json.dumps(k) + "\n")


# ---- ops 2026-11-15 (user-approved efficiency change 2): verify_reuse ------------------------------------------------
# Before queuing a re-score for a RELEASE row, look at the VERIFY.json of what was released (film_reexport/out/<sid>/ for
# FILM rows, fixes_staged/<sid>[__*]/ for the others; both are checked). Reuse its L1 verdict as the re-score ONLY if
#  (a) VERIFY scene_usda_md5 == md5 of the released scene.usda (the staged NAS copy: isaac/scene.usda, eval: scene.usda),
#  (b) VERIFY goal_md5 (or base_twin_task_md5) == md5 of the released goal file on the NAS (twin/task.json; eval: task_definition.json),
#  (c) every grader md5 VERIFY records (level1/doab_eval/twin_info/measure_start) == live fleet md5, and it records at least
#      level1 and doab_eval, and
#  (d) it has an L1 verdict_line (L1_after / level1 / top level).
# Otherwise re-score as before. Every decision is logged ("verify_reuse" / "verify_reuse skip"). TARGETED rows always run.
# Dry run: touch l1rs/VERIFY_REUSE_DRYRUN (decisions are logged, nothing is reused).
# Exclusions (coordinator, film npy bug): l1_evidence INVALID; film VERIFY < 2026-11-15T00:58Z with a .npy goal; no explicit L1 PASS.
import hashlib, re as _re
GRADERS = {"level1": "isaac_doab/level1.py", "doab_eval": "isaac_doab/doab_eval.py", "twin_info": "isaac_doab/twin_info.py",
           "measure_start": "isaac_doab/measure_start.py"}
_LIVE = {"t": 0, "m": {}}


def live_graders():
    if time.time() - _LIVE["t"] > 600:
        rc, out = rsh(BVM, "cd ~/rss && md5sum " + " ".join(GRADERS.values()), 60)
        m = {}
        for l in out.splitlines():
            p = l.split()
            for k, f in GRADERS.items():
                if len(p) == 2 and p[1] == f: m[k] = p[0][:8]
        if len(m) == len(GRADERS): _LIVE.update(t=time.time(), m=m)
    return _LIVE["m"]


def _nas_md5(path):
    try:
        r = subprocess.run(["timeout", "120", "md5sum", path], capture_output=True, text=True)
        return r.stdout.split()[0] if r.returncode == 0 else None
    except Exception:
        return None


def _verify_candidates(sid):
    B = "gs://rss-frozen1000-sync"
    # ops 2026-11-15: eval scenes' fixes_staged dirs may lack the eval_N__ prefix (e.g. raw_830e9248a4ce__tri3): also list <bare id>[__*]
    bare = _re.sub(r"^eval_\d+__", "", sid)
    extra = f" '{B}/fixes_staged/{bare}/VERIFY.json' '{B}/fixes_staged/{bare}__*/VERIFY.json'" if bare != sid else ""
    rc, out = rsh(BVM, f"gsutil ls {B}/film_reexport/out/{sid}/VERIFY.json '{B}/fixes_staged/{sid}/VERIFY.json' '{B}/fixes_staged/{sid}__*/VERIFY.json'{extra} 2>/dev/null", 120)
    return [u for u in out.split() if u.startswith("gs://") and u.endswith("/VERIFY.json")]


def verify_reuse_decision(sid, kind, scene_md5):
    """-> (row_fields or None, reason). Pure decision; no state change."""
    live = live_graders()
    if len(live) < 4: return None, "live grader md5s unavailable"
    goal_rel = "task_definition.json" if kind == "eval" else "twin/task.json"
    goal = None
    reasons = []
    for u in _verify_candidates(sid) or []:
        on(BVM); v = svc.bucket_json(u)
        if not isinstance(v, dict): reasons.append(f"{u.split('/')[-2]}: unreadable"); continue
        tag = u.split("/")[-3] + "/" + u.split("/")[-2]
        # coordinator 2026-11-15 (film npy bug: deformable_points .npy not copied -> L1 0/N on both arms, "no regression" ACCEPTED):
        # NEVER reuse (always re-score): (1) any VERIFY with l1_evidence INVALID; (2) a film VERIFY written before
        # 2026-11-15T00:58Z (or undated) whose released goal references .npy files; (3) no explicit L1 PASS on its own bundle.
        _txt = json.dumps(v)
        if _re.search(r'"l1_evidence"\s*:\s*"INVALID', _txt) or "INVALID (npy" in _txt:
            reasons.append(f"{tag}: l1_evidence INVALID (npy bug) -> never reuse"); continue
        if "/film_reexport/" in u and str(v.get("verified_utc") or "") < "2026-11-15T00:58Z":
            try: _g = open(f"{shim.NAS}/{sid}/{goal_rel}", errors="replace").read()
            except Exception: _g = None
            if _g is None or ".npy" in _g:
                reasons.append(f"{tag}: film VERIFY {v.get('verified_utc')} < 00:58Z and goal {'unreadable' if _g is None else 'uses .npy'} -> never reuse"); continue
        _l1 = v.get("L1_after") if isinstance(v.get("L1_after"), dict) else (v.get("level1") if isinstance(v.get("level1"), dict) else {})
        _vl = str(_l1.get("verdict_line") or v.get("verdict_line") or "").upper()
        _film_ok = ("/film_reexport/" not in u) or ((v.get("level1") or {}).get("reexport") or {}).get("pass") is True
        if not (_l1.get("pass") is True and "GOAL VALID" in _vl and "INVALID" not in _vl and _film_ok):
            reasons.append(f"{tag}: no explicit L1 PASS on its own bundle -> never reuse"); continue
        sm = v.get("scene_usda_md5")
        if not sm: reasons.append(f"{tag}: no scene_usda_md5"); continue
        if not scene_md5 or not str(scene_md5).startswith(str(sm)[:32]) and not str(sm).startswith(str(scene_md5)[:32]):
            reasons.append(f"{tag}: scene {str(sm)[:8]} != released {str(scene_md5)[:8]}"); continue
        gm = v.get("goal_md5") or v.get("base_twin_task_md5")
        if not gm: reasons.append(f"{tag}: no goal md5"); continue
        goal = goal or _nas_md5(f"{shim.NAS}/{sid}/{goal_rel}")   # NAS read only when a VERIFY got this far
        if not goal: reasons.append(f"{tag}: released goal {goal_rel} unreadable"); continue
        if not goal.startswith(str(gm)[:32]): reasons.append(f"{tag}: goal {str(gm)[:8]} != released {goal[:8]}"); continue
        rec = {}
        def walk(o, p=""):
            if isinstance(o, dict):
                for k, x in o.items():
                    if k != "library_md5": walk(x, p + "." + k)
            elif isinstance(o, str):
                m = _re.search(r"(level1|doab_eval|twin_info|measure_start)_md5$", p)
                if m: rec.setdefault(m.group(1), set()).add(o[:8])
        walk(v)
        if not {"level1", "doab_eval"} <= set(rec): reasons.append(f"{tag}: graders recorded {sorted(rec)} (need level1+doab_eval)"); continue
        bad = {k: sorted(x) for k, x in rec.items() if x != {live[k]}}
        if bad: reasons.append(f"{tag}: grader md5 {bad} != live"); continue
        l1 = v.get("L1_after") if isinstance(v.get("L1_after"), dict) else (v.get("level1") if isinstance(v.get("level1"), dict) else {})
        vl = l1.get("verdict_line") or v.get("verdict_line")
        if not vl: reasons.append(f"{tag}: no L1 verdict_line"); continue
        return dict(verdict_line=vl, held=l1.get("held", ""), checks=l1.get("checks", ""), src=u, run_utc=l1.get("run_utc", ""),
                    graders=",".join(f"{k}={sorted(x)[0]}" for k, x in sorted(rec.items()))), "match"
    return None, "; ".join(reasons) or "no VERIFY.json found"


def enqueue(st, sid, fid, rel, ft, kind, md5, old, reason, seq=None):
    if seq is None: st.seq += 1; seq = st.seq
    e = dict(seq=seq, sid=sid, fid=fid, rel_utc=rel, fix_type=ft, kind=kind, scene_md5=md5, old_verdict=old, reason=reason)
    if ft.startswith("TARGETED"): e.update(INJ_OPTS.pop(sid, {}))
    if not ft.startswith("TARGETED"):
        try:
            r, why = verify_reuse_decision(sid, kind, md5)
        except Exception as ex:
            r, why = None, "error " + repr(ex)[:150]
        if r and not (D / "VERIFY_REUSE_DRYRUN").exists():
            row = [sid, "verify_reuse", svc.verdict_of(r["verdict_line"]), r["held"], "", r["verdict_line"], 0, r["run_utc"], "", "", "", "", "",
                   "", fid, kind, svc.utc(time.time()), old, f"verify_reuse {r['src']} graders {r['graders']} | {reason}"]
            st.emit(t="result", sid=sid, fid=fid, seq=seq, row=row); st.want.pop(sid, None)
            log("verify_reuse", sid, svc.verdict_of(r["verdict_line"]), r["src"], r["graders"]); return
        log("verify_reuse dry-run MATCH (would reuse)" if r else "verify_reuse skip", sid, kind, ft, (r or {}).get("src", "") if r else why[:300])
    if kind == "rss" and not md5.startswith("forced:"):
        on(BVM); v = svc.bucket_json(f"{svc.STAGED}/{sid}/VERIFY.json")
        la = (v or {}).get("L1_after") or {}
        if v and v.get("scene_usda_md5") == md5 and isinstance(la.get("pass"), bool):
            st.emit(t="carried", sid=sid, fid=fid, seq=seq, pass_=la["pass"]); log("carried (VERIFY md5 match)", sid, la["pass"]); st.want.pop(sid, None); return
    if l2_shaped(sid, kind): e["l2direct"] = True; log("l2direct (L2-only task: direct level1.py on Spot, no agent)", sid)
    elif not e.get("agent"):
        try:
            g, why = released_goal(sid, kind, md5.split(":", 1)[-1])
        except Exception as ex:
            g, why = None, "error " + repr(ex)[:150]
        lg = None
        if not g and (D / "USE_LAST_VALID_GOAL").exists():
            e["lg_checked"] = True
            try: lg, lwhy = last_valid_goal(sid, kind, md5.split(":", 1)[-1])
            except Exception as ex: lg, lwhy = None, "error " + repr(ex)[:150]
            if not lg: why += " | last valid goal: " + lwhy
        if g: e["sgoal"] = g; log("sgoal (released goal: direct level1.py on Spot, no agent)", sid, kind, g["md5"][:8], g["src"])
        elif lg: e["sgoal"] = lg; log("sgoal (last valid goal: direct level1.py on Spot, no agent)", sid, kind, lg["md5"][:8], lg["src"])
        else: log("sgoal skip (no released goal: LLM agent builds the goal)", sid, kind, why[:400])
    st.want[sid] = e
    log("queued", seq, sid, kind, ft, "(re-run after the running one)" if sid in st.run else "")


def releases(st):
    s = dict(off=st.off, lines=st.lines)
    rows = shim.new_rows(s); st.off, st.lines = s["off"], s["lines"]
    inj = [l.rstrip("\n").split("\t") for l in open(D / "inject.tsv")] if (D / "inject.tsv").exists() else []
    n0 = getattr(st, "inj_n", 0)
    for f in inj[n0:]:  # targeted requests (sid <TAB> who/why): full L1 on the NAS-released version
        if len(f) >= 2 and f[0]:
            rows.append((f[0], "TARGETED " + f[1], svc.utc(time.time())))
            INJ_OPTS[f[0]] = parse_opts(f[2] if len(f) > 2 else "")
            log("inject", f[0], f[1], INJ_OPTS[f[0]] or "")
    st.inj_n = len(inj)
    if not rows and not getattr(st, "pend", None): return
    import csv
    paths = {r["scene_id"]: r["frozen_id"] for r in csv.DictReader(open(shim.DESK / "frozen1000_paths.csv"))}
    if any(sid not in paths for sid, _, _ in rows):
        # Desktop map can lag a REPOINT/REBUILD: the release agent's canonical map on the NAS (read only when needed)
        try:
            nas = {r["scene_id"]: r["frozen_id"] for r in csv.DictReader(open(shim.NAS + "/FROZEN1000_PATHS.csv"))}
        except Exception as ex:
            nas = {}; log("PROBLEM NAS FROZEN1000_PATHS.csv read failed", repr(ex))
        fids = set(paths.values()) | set(nas.values())
        for sid, ft, _ in rows:
            if sid in paths: continue
            core = sid.split("__", 1)[1] if "__" in sid else sid
            fid = nas.get(sid) or (core if core in fids else None)
            if fid: paths[sid] = fid; log("mapped via", "NAS FROZEN1000_PATHS" if nas.get(sid) else "core id", sid, "->", fid, ft)
    want = {}
    for sid, ft, t in rows: want[sid] = (ft, t)
    # 2026-11-18 coordinator: GOAL_ADD (lastgoal) rows add a goal that was ALREADY re-scored VALID on the same bundle (gated at write);
    # re-running all 557 duplicates work and takes slots from fixes -> skip them
    for sid in [k for k, (ft, _) in want.items() if "GOAL_ADD (lastgoal" in ft]:
        want.pop(sid)
    todo = []
    prio = set(l.split()[0] for l in open(D / "prio_release.txt") if l.strip()) if (D / "prio_release.txt").exists() else set()
    for sid, (ft, t) in list(want.items()):  # owner-flagged scenes: priority once their RELEASE row lands (not before)
        if sid in prio and not ft.startswith("TARGETED"):
            want[sid] = ("TARGETED(prio release) " + ft, t); log("priority release row", sid, ft)
    for sid, (ft, t) in want.items():
        fid = paths.get(sid)
        if not fid: log("PROBLEM release row for a scene not in frozen1000_paths.csv (not re-run)", sid, ft); continue
        if subprocess.run(["timeout", "60", "test", "-d", f"{shim.NAS}/{sid}"]).returncode:
            log("released folder missing (moved out?), not re-run", sid, ft); continue
        todo.append((sid, fid, ft, t))
    # coordinator 2026-11-14: stage at most 12 per pass so launches/collection keep running between passes
    pend = [tuple(x) for x in getattr(st, "pend", []) if "GOAL_ADD (lastgoal" not in str(x[2])]; ps = {x[0] for x in pend}
    todo = pend + [x for x in todo if x[0] not in ps]
    todo.sort(key=lambda x: 0 if x[2].startswith("TARGETED") else 1)
    # 2026-11-17 full re-score: 36 per pass (uploads stay at most 3 parallel); 12/pass was ~36 scenes/h
    st.pend = [list(x) for x in todo[60:]]; todo = todo[:60]
    if st.pend: log("staging capped: 60 this pass (skips are fast; uploads still <=3 parallel),", len(st.pend), "carried to next pass")
    old = shim.status_verdicts({x[1] for x in todo})
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as ex:  # at most 3 uploads at once
        staged = list(ex.map(lambda x: (x, shim.stage(x[0])), todo))
    for (sid, fid, ft, t), r in staged:
        if r: enqueue(st, sid, fid, t, ft, r[0], ("forced:" + r[1]) if ft.startswith("TARGETED") else r[1], old.get(fid, ""),
                      (ft if ft.startswith("TARGETED") else f"release {ft}") + f" {t}")
    st.save()


UNR = {}  # spot VM -> consecutive unreachable polls


def running():
    res = {}
    for vm in VMS:
        on(vm); n1, nall, sids = svc.running()
        res[vm] = None if n1 is None else (n1, nall, sids)
        UNR[vm] = UNR.get(vm, 0) + 1 if n1 is None else 0
        if n1 is None:
            if vm.startswith("rss-pool-"):
                if UNR[vm] in (1, 3): log("spot unreachable (preempted/stopped?)", vm, UNR[vm])
            else: log("PROBLEM ssh/pgrep failed", vm)
    return res


# ---- coordinator-approved 2026-11-15: L2-only tasks get a DIRECT level1.py run (no agent session) on a Spot runner -------------
# enqueue(): rss scene whose released task has 0 L1 checks + level2_checks_* -> entry["l2direct"]=True.
# feed(): such entries launch only on rss-pool-* VMs (free L1 slot), via L1D_SCRIPT: rsync the staged scene
#   (to_gcp/doability/<sid>), run the LIVE ~/rss/isaac_doab/level1.py --bundle isaac --twin twin --goal level1/doability/goal.json
#   (stored goal), upload level1_result.json + meta.json (grader md5s, goal md5, rc) to from_gcp/l1direct/<sid>/<tag>/.
# collect_direct(): on meta.json -> L2_ONLY if stable, finite, no joint breaks, no failing checks -> row GOAL VALID +
#   corrected VALID / held_note L2_ONLY (status override + flips via apply); else UNSTABLE/SCENE DEFECT row.
#   No meta after 75 min -> one retry, then INFRA FAIL.
L1D_BUCKET = "gs://rss-frozen1000-sync/from_gcp/l1direct"
L1D_SCRIPT = r"""set -u; export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y; SID=$1; TAG=$2; B=gs://rss-frozen1000-sync; O=$B/from_gcp/l1direct/$SID/$TAG; W=~/rss/l1direct/$TAG
rm -rf $W; mkdir -p $W/scene $W/out
setsid nohup bash -c "
  gsutil -m -q rsync -r $B/to_gcp/doability/$SID $W/scene > $W/sync.log 2>&1
  timeout 3600 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $W/scene/isaac --twin $W/scene/twin --goal $W/scene/level1/doability/goal.json --out $W/out > $W/l1.log 2>&1; rc=\$?
  cd ~/rss/isaac_doab; g=\$(for f in level1.py doab_eval.py twin_info.py measure_start.py; do printf '\"%s\":\"%s\",' \${f%.py} \$(md5sum < \$f | cut -c1-8); done)
  gm=\$(md5sum < $W/scene/level1/doability/goal.json | cut -c1-32)
  [ -f $W/out/level1_result.json ] && gsutil -q cp $W/out/level1_result.json $O/level1_result.json
  gsutil -q cp $W/l1.log $O/l1.log
  printf '{\"rc\":%s,\"graders\":{%s\"_\":\"\"},\"goal_md5\":\"%s\",\"host\":\"%s\",\"end\":\"%s\"}' \$rc \"\$g\" \$gm \$(hostname) \$(date -u +%FT%TZ) > $W/meta.json
  gsutil -q cp $W/meta.json $O/meta.json
" > /dev/null 2>&1 < /dev/null &
echo L1D_STARTED $TAG
"""


def l2_shaped(sid, kind):
    if kind != "rss": return False
    try: t = json.load(open(f"{shim.NAS}/{sid}/twin/task.json"))
    except Exception: return False
    suc = t.get("success") if isinstance(t.get("success"), dict) else {}
    return not suc.get("checks") and any(k.startswith("level2_checks") and v for d in (t, suc) for k, v in d.items())


# ---- ops 2026-11-15 (bug found by tri2 18:24Z): re-score released fixes with the RELEASED goal ---------------------------
# Before: a RELEASE row not reused by verify_reuse went to the LLM agent, which builds its OWN goal from prior_goal.json, so
# released fixes were graded on goals that were never the fix (R150 / e77b8baf scored NOT SHOWN; 10/10 and 21/21 with the
# released goal). Now enqueue() asks released_goal(); when the release carries a goal, the entry gets e["sgoal"] and runs
# like l2direct: LIVE ~/rss/isaac_doab/level1.py on a Spot runner, on the staged released bundle (to_gcp/doability/<sid>,
# rss: --bundle isaac --twin twin; eval: --bundle . --task doab/task_rss.json --info doab/doab_info.json), with that goal and
# the .npy files it references (copied from the goal's own folder). Released goal, in order:
#  (1) NAS <sid>/level1/doability/goal.json whose md5 or sha256 appears in a RELEASE_LOG row of <sid> (GOAL / FILM+GOAL rows),
#      or equals a goal md5 recorded in a VERIFY.json of the fix (film_reexport/out/<sid>/, fixes_staged/<sid>[__*]/);
#  (2) fixes_staged/<sid>[__*]/goal_used.json of a VERIFY whose scene_usda_md5 == the released scene md5 (and, if VERIFY
#      records a goal md5, goal_used.json matches it).
# No released goal -> LLM agent path as before. inject.tsv option "agent" forces the agent path.
# Verdict (collect_direct): GOAL VALID only if level1 pass and stable/finite, no joint breaks, no failing checks; else
# UNSTABLE (not stable/finite) / SCENE DEFECT (joint breaks) / NOT SHOWN (failing or unmeasured checks). Grader md5s must be
# the live fleet md5s and the goal md5 the one decided here; otherwise (or no result) 1 retry, then INFRA FAIL.
# Backup before this change: orch.py.bak_stagedgoal.
import hashlib as _hl, os as _os
_RLC = {"size": -1, "rows": {}}


def release_rows(sid):
    try:
        size = int(subprocess.run(["timeout", "60", "stat", "-c", "%s", shim.RL], capture_output=True, text=True).stdout.strip())
    except Exception:
        return _RLC["rows"].get(sid, [])
    if size != _RLC["size"]:
        r = subprocess.run(["timeout", "120", "cat", shim.RL], capture_output=True)
        if r.returncode == 0:
            rows = {}
            for l in r.stdout.decode(errors="replace").splitlines():
                f = l.split("\t")
                if len(f) >= 3: rows.setdefault(f[1], []).append(f)
            _RLC.update(size=size, rows=rows)
    return _RLC["rows"].get(sid, [])


def _bucket_md5(u):
    rc, out = rsh(BVM, f"gsutil -q cat {shlex.quote(u)} | md5sum", 120)
    m = out.split()[0] if rc == 0 and out.split() else ""
    return m if len(m) == 32 and m != "d41d8cd98f00b204e9800998ecf8427e" else None


def released_goal(sid, kind, scene_md5):
    """-> ({url, md5, src} or None, reason). url = bucket copy of the released goal (its folder holds its .npy files)."""
    B = "gs://rss-frozen1000-sync"
    if kind == "eval":
        for f in ("doab/task_rss.json", "doab/doab_info.json"):
            if subprocess.run(["timeout", "60", "test", "-f", f"{shim.NAS}/{sid}/{f}"]).returncode:
                return None, f"eval package has no {f} (needs the agent's --package-task)"
    ng = f"{shim.NAS}/{sid}/level1/doability/goal.json"
    nm = _nas_md5(ng)
    nas = dict(url=f"{B}/to_gcp/doability/{sid}/level1/doability/goal.json", md5=nm)
    if nm:
        try: ns = _hl.sha256(open(ng, "rb").read()).hexdigest()
        except Exception: ns = None
        for f in reversed(release_rows(sid)):
            txt = "\t".join(f[2:5])
            if nm in txt or (ns and ns in txt):
                return dict(nas, src=f"NAS level1/doability/goal.json in RELEASE_LOG {f[0]} {f[2][:40]}"), "release log"
    cands, reasons = [], []
    for u in _verify_candidates(sid) or []:
        on(BVM); v = svc.bucket_json(u)
        tag = u.split("/")[-3] + "/" + u.split("/")[-2]
        if not isinstance(v, dict): reasons.append(f"{tag}: unreadable"); continue
        gms = {str(x)[:32] for x in (v.get("goal_md5"), (v.get("level1") or {}).get("goal_md5") if isinstance(v.get("level1"), dict) else None,
                                     (v.get("L1_after") or {}).get("goal_md5") if isinstance(v.get("L1_after"), dict) else None) if x}
        if nm and nm in gms:
            return dict(nas, src=f"NAS level1/doability/goal.json = goal md5 of {tag}/VERIFY.json"), "verify goal md5"
        if "/fixes_staged/" not in u: reasons.append(f"{tag}: goal md5s {sorted(x[:8] for x in gms)} != NAS {str(nm)[:8]}"); continue
        sm = str(v.get("scene_usda_md5") or "")
        if not sm or not scene_md5 or scene_md5 == "none" or sm[:32] != str(scene_md5)[:32]:
            reasons.append(f"{tag}: scene {sm[:8]} != released {str(scene_md5)[:8]}"); continue
        gu = u.rsplit("/", 1)[0] + "/goal_used.json"
        gm = _bucket_md5(gu)
        if not gm: reasons.append(f"{tag}: no goal_used.json"); continue
        if gms and gm not in gms: reasons.append(f"{tag}: goal_used {gm[:8]} != VERIFY goal md5 {sorted(x[:8] for x in gms)}"); continue
        cands.append(dict(url=gu, md5=gm, src=f"{tag}/goal_used.json (VERIFY scene md5 = released{'' if not nm else '; NAS goal ' + nm[:8] + ' not in RELEASE_LOG'})"))
    if cands:
        if len({c["md5"] for c in cands}) > 1:
            return None, "several fixes_staged goals for the released scene: " + "; ".join(f"{c['src'].split('/goal_used')[0]} {c['md5'][:8]}" for c in cands)
        return cands[0], "fixes_staged goal_used"
    return None, ("NAS goal " + (f"{nm[:8]} not in RELEASE_LOG/VERIFY" if nm else "absent")) + "; " + ("; ".join(reasons) or "no VERIFY.json")


# ---- PREPARED 2026-11-17 (inactive unless l1rs/USE_LAST_VALID_GOAL exists): last valid goal instead of the LLM agent ---------
# When released_goal() finds nothing, use the goal the scene's LAST VALID Level 1 run used (l1rs/lastgoal_map.tsv, built
# offline from from_gcp/doability_level1 + from_gcp/l1direct; goal + its .npy frozen under scratch/coordinator/lastgoal/goals/).
# Only rows with status=found (staged scene md5 == released md5, scene not re-staged after the run, agent did not change it),
# task unchanged since the run, verdict not GOAL INVALID, and whose released md5 == this entry's staged md5. Runs exactly like a
# released goal (e["sgoal"]: L1G_SCRIPT, npy copied from the goal folder, sgoal_verdict checks the goal md5).
# Entries already queued for the agent are converted once in feed() (e["lg_checked"]). No flag -> no change.
LASTGOAL_MAP = D / "lastgoal_map.tsv"
_LGC = {"mt": None, "rows": {}}


def last_valid_goal(sid, kind, scene_md5):
    """-> ({url, md5, src, lastgoal} or None, reason)."""
    try: mt = LASTGOAL_MAP.stat().st_mtime
    except Exception: return None, "no lastgoal_map.tsv"
    if mt != _LGC["mt"]:
        with open(LASTGOAL_MAP) as f:
            hdr = f.readline().rstrip("\n").split("\t")
            _LGC.update(mt=mt, rows={r.get("sid"): r for r in (dict(zip(hdr, l.rstrip("\n").split("\t"))) for l in f)})
    r = _LGC["rows"].get(sid)
    if not r: return None, "not in lastgoal_map"
    if r.get("status") != "found" or r.get("bundle_md5_matched") != "Y" or r.get("task_unchanged_since_run") != "Y":
        return None, f"map row {r.get('status')} matched={r.get('bundle_md5_matched')} task={r.get('task_unchanged_since_run')}"
    if "GOAL INVALID" in r.get("run_verdict", ""): return None, "last valid run was GOAL INVALID"
    if not scene_md5 or str(r.get("release_scene_md5"))[:32] != str(scene_md5)[:32]:
        return None, f"map release md5 {str(r.get('release_scene_md5'))[:8]} != staged {str(scene_md5)[:8]}"
    if kind == "eval":   # L1G_SCRIPT scores eval packages with the package's own doab task/info (as released_goal requires)
        for f in ("doab/task_rss.json", "doab/doab_info.json"):
            if subprocess.run(["timeout", "60", "test", "-f", f"{shim.NAS}/{sid}/{f}"]).returncode:
                return None, f"eval package has no {f}"
    if len(r.get("goal_md5", "")) != 32 or not r.get("goal_url", "").startswith("gs://"): return None, "map row has no goal"
    return dict(url=r["goal_url"], md5=r["goal_md5"], lastgoal=True,
                src=f"last valid goal of {r.get('source_run')} ({r.get('run_verdict')}; map {r.get('source_goal_url', '')})"), "last valid goal"


L1G_SCRIPT = r"""set -u; SID=$1; TAG=$2; KIND=$3; GURL=$4; TMO=$5; shift 5; W=~/rss/l1direct/$TAG   # rest: entry env K=V ...
rm -rf $W; mkdir -p $W/scene $W/out $W/goal
cat > $W/run.sh <<'EOF'
set -u; export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
SID=$1; TAG=$2; KIND=$3; GURL=$4; TMO=$5; B=gs://rss-frozen1000-sync; O=$B/from_gcp/l1direct/$SID/$TAG; W=$HOME/rss/l1direct/$TAG
gsutil -m -q rsync -r $B/to_gcp/doability/$SID $W/scene > $W/sync.log 2>&1
err=""; rc=-1
gsutil -q cp "$GURL" $W/goal/goal.json >> $W/sync.log 2>&1 || err="goal copy failed"
GD=$(dirname "$GURL")
if [ -z "$err" ]; then
  for n in $(grep -o '"[^"]*\.npy"' $W/goal/goal.json | tr -d '"' | sort -u); do
    case "$n" in /*|*..*) err="$err npy path not relative: $n";;
      *) mkdir -p "$W/goal/$(dirname "$n")"; gsutil -q cp "$GD/$n" "$W/goal/$n" >> $W/sync.log 2>&1 || err="$err npy missing: $n";; esac
  done
fi
if [ -z "$err" ]; then
  if [ "$KIND" = eval ]; then A="--bundle $W/scene --task $W/scene/doab/task_rss.json --info $W/scene/doab/doab_info.json"
  else A="--bundle $W/scene/isaac --twin $W/scene/twin"; fi
  timeout $TMO $HOME/rss/isaac/bin/python $HOME/rss/isaac_doab/level1.py $A --goal $W/goal/goal.json --out $W/out > $W/l1.log 2>&1; rc=$?
fi
cd $HOME/rss/isaac_doab; g=$(for f in level1.py doab_eval.py twin_info.py measure_start.py; do printf '%s=%s,' ${f%.py} $(md5sum < $f | cut -c1-8); done)
gm=$(md5sum < $W/goal/goal.json 2>/dev/null | cut -c1-32)
[ -f $W/out/level1_result.json ] && gsutil -q cp $W/out/level1_result.json $O/level1_result.json
[ -f $W/l1.log ] && gsutil -q cp $W/l1.log $O/l1.log
python3 -c 'import json,sys; a=sys.argv; print(json.dumps(dict(rc=int(a[1]), graders=dict(x.split("=") for x in a[2].split(",") if x), goal_md5=a[3], host=a[4], end=a[5], err=a[6].strip(), goal_url=a[7])))' \
  "$rc" "$g" "$gm" "$(hostname)" "$(date -u +%FT%TZ)" "$err" "$GURL" > $W/meta.json
gsutil -q cp $W/meta.json $O/meta.json
EOF
(setsid nohup env "$@" bash $W/run.sh "$SID" "$TAG" "$KIND" "$GURL" "$TMO" > /dev/null 2>&1 < /dev/null &)
echo L1G_STARTED $TAG
"""


def sgoal_verdict(r, meta, live, want_md5):
    """-> (verdict or None for infra, detail). Pure: same rules for the test and the service."""
    if meta.get("err"): return None, "l1direct-goal: " + str(meta["err"])[:200]
    g = {k: v for k, v in (meta.get("graders") or {}).items() if k in GRADERS}
    if len(live) < 4: return None, "live grader md5s unavailable"
    bad = {k: v for k, v in g.items() if live.get(k) != v}
    if bad or len(g) < 4: return None, f"grader md5s {g} != live {live}"
    if str(meta.get("goal_md5"))[:32] != str(want_md5)[:32]: return None, f"goal md5 {str(meta.get('goal_md5'))[:8]} != released {str(want_md5)[:8]}"
    if not r: return None, f"no level1_result (rc {meta.get('rc')})"
    ch = [c for c in (r.get("checks") or []) if isinstance(c, dict)]
    # 2026-11-17: a check whose final state passes but whose history part is deferred to Level 2 (level1 marks
    # detail.history_pending + final_state_pass, and its own top-level pass is True) is not a Level 1 failure
    # (precedent: held/history clauses go to Level 2).
    def _hist_ok(c):
        d = c.get("detail") or {}
        if c.get("pass") is None and d.get("history_pending") is True and d.get("final_state_pass") is True: return True
        # USER 2026-11-19 (GX011139): a pure episode-count/history check deferred to Level 2 (nothing unmeasurable) is L1-OK
        # level1 tags such a check unmeasurable "a sample could not be judged" because the history sample is deferred; accept only that reason
        return (c.get("pass") is None and bool(d.get("history_deferred"))
                and c.get("unmeasurable") in (None, "", "a sample could not be judged") and not d.get("unmeasurable"))
    fails = [c for c in ch if c.get("pass") is not True and not _hist_ok(c)]
    npass = len(ch) - len(fails)
    why = (f"checks {npass}/{len(ch)}, pass={r.get('pass')} stable={r.get('stable')} finite={r.get('finite')} "
           f"joint_breaks={len(r.get('joint_breaks') or [])} unmeasurable={len(r.get('unmeasurable') or [])}")
    if fails:
        why += "; failing " + "; ".join(str(((c.get("check") or {}).get("type") or c.get("name") or "?")) + "(" +
                                        ",".join(str(x) for x in ((c.get("check") or {}).get("args") or {}).values())[:60] + ")->" + str(c.get("value"))[:10] for c in fails[:3])
    if r.get("pass") is True and r.get("stable") is True and r.get("finite") is not False and not r.get("joint_breaks") and not r.get("failing") and not fails and ch:
        return "GOAL VALID", why
    if r.get("stable") is not True or r.get("finite") is False: return "UNSTABLE", why
    if r.get("joint_breaks"): return "SCENE DEFECT", why
    return "NOT SHOWN", why


def launch_direct(st, vm, sid, e):
    if e.get("sgoal"):
        st.ctr += 1; tag = f"l1g_{st.ctr:03d}"
        # ops 2026-11-15 (evaluator): honour the entry's inject env + minutes (as the TARGETED agent path does); default 60 min
        mins = max(60, e.get("minutes", 60)) if e.get("_retry") else e.get("minutes", 60)
        envs = " ".join(shlex.quote(x) for x in (e.get("env") or "").split())
        rc, out = rsh(vm, f"bash -s {shlex.quote(sid)} {tag} {e['kind']} {shlex.quote(e['sgoal']['url'])} {mins * 60} {envs}", 120, L1G_SCRIPT)
        if "L1G_STARTED" not in out:
            log("PROBLEM l1direct-goal launch fail", vm, sid, out[-200:].replace("\n", " ")); return False
        st.run[sid] = dict(entry=e, t=time.time(), tag=tag, retry=bool(e.get("_retry")), vm=vm, direct=True, sgoal=True, minutes=mins)
        log("launch l1direct-goal", vm, tag, sid, e["sgoal"]["md5"][:8], f"minutes={mins}", e.get("env", "")); return True
    st.ctr += 1; tag = f"l1d_{st.ctr:03d}"
    rc, out = rsh(vm, f"bash -s {sid} {tag}", 120, L1D_SCRIPT)
    if "L1D_STARTED" not in out:
        log("PROBLEM l1direct launch fail", vm, sid, out[-200:].replace("\n", " ")); return False
    st.run[sid] = dict(entry=e, t=time.time(), tag=tag, retry=bool(e.get("_retry")), vm=vm, direct=True)
    log("launch l1direct", vm, tag, sid); return True


def collect_direct(st):
    for sid, j in list(st.run.items()):
        if not j.get("direct"): continue
        e, t, tag = j["entry"], j["t"], j["tag"]
        on(BVM); meta = svc.bucket_json(f"{L1D_BUCKET}/{sid}/{tag}/meta.json")
        if not isinstance(meta, dict):
            if time.time() - t < max(75, j.get("minutes", 60) + 15) * 60: continue
            del st.run[sid]
            if st.retried.get(sid) == e["seq"]:
                row = [sid, j["vm"] + " (l1direct)", "INFRA FAIL", "", "", "l1direct: no meta.json after 75 min (twice)", 0, "", "", "", "", "", "", "",
                       e["fid"], e["kind"], svc.utc(t), e["old_verdict"], e["reason"]]
                st.emit(t="result", sid=sid, fid=e["fid"], seq=e["seq"], row=row, direct=True, l2ok=False); continue
            st.retried[sid] = e["seq"]; st.want[sid] = dict(e, _retry=1); log("requeue l1direct (no result, 1 retry)", sid); continue
        r = svc.bucket_json(f"{L1D_BUCKET}/{sid}/{tag}/level1_result.json"); r = r if isinstance(r, dict) else {}
        if j.get("sgoal"):
            sg = e["sgoal"]
            verdict, why = sgoal_verdict(r, meta, live_graders(), sg["md5"])
            del st.run[sid]
            if verdict is None and st.retried.get(sid) != e["seq"]:
                st.retried[sid] = e["seq"]; st.want[sid] = dict(e, _retry=1); log("requeue l1direct-goal (1 retry)", sid, why); continue
            g = ",".join(f"{k}={v}" for k, v in sorted((meta.get("graders") or {}).items()))
            vl = f"{verdict or 'INFRA FAIL'}: level1 direct with the {'last valid' if sg.get('lastgoal') else 'released'} goal (no agent):{why}; graders {g}; goal {sg['md5'][:8]} from {sg['src']}"
            row = [sid, j["vm"] + " (l1direct-goal)", verdict or "INFRA FAIL", (r.get("pass") is True) if r else "", "", vl, 0, meta.get("end", ""),
                   "", "", "", "", "", len(r.get("checks") or []) if r else "", e["fid"], e["kind"], svc.utc(t), e["old_verdict"],
                   e["reason"] + f" | l1direct-goal {L1D_BUCKET}/{sid}/{tag}/ goal {sg['url']}"]
            st.emit(t="result", sid=sid, fid=e["fid"], seq=e["seq"], row=row, direct=True, l2ok=False)
            log("l1direct-goal result", sid, verdict or "INFRA FAIL", why[:200]); continue
        fails = [c for c in (r.get("checks") or []) if isinstance(c, dict) and c.get("pass") is False]
        ok = bool(r) and r.get("stable") is True and r.get("finite") is not False and not r.get("joint_breaks") and not r.get("failing") and not fails
        why = (f"stable={r.get('stable')} finite={r.get('finite')} joint_breaks={len(r.get('joint_breaks') or [])} failing={len(fails) + len(r.get('failing') or [])}"
               if r else f"no level1_result (rc {meta.get('rc')})")
        g = ",".join(f"{k}={v}" for k, v in sorted((meta.get("graders") or {}).items()) if k != "_")
        verdict = "GOAL VALID" if ok else ("SCENE DEFECT" if r else "INFRA FAIL")
        row = [sid, j["vm"] + " (l1direct)", verdict, "", "", f"{'L2_ONLY: ' if ok else ''}level1 direct (no agent): {why}; graders {g}; goal {str(meta.get('goal_md5'))[:8]}",
               0, meta.get("end", ""), "", "", "VALID" if ok else "", "L2_ONLY" if ok else "", "", len(r.get("checks") or []),
               e["fid"], e["kind"], svc.utc(t), e["old_verdict"], e["reason"] + f" | l1direct {L1D_BUCKET}/{sid}/{tag}/"]
        del st.run[sid]
        st.emit(t="result", sid=sid, fid=e["fid"], seq=e["seq"], row=row, direct=True, l2ok=ok)
        log("l1direct result", sid, verdict, why)


def collect(st, rn):
    busy = set()
    for vm, r in rn.items():
        if not r and vm.startswith("rss-pool-") and UNR.get(vm, 0) >= 3: continue  # spot gone: let GRACE/retry handle its runs
        busy |= r[2] if r else {s for s, j in st.run.items() if j.get("vm", "rss-fix-l4d") == vm}
    # 2026-11-15: Spot preemption must not burn the one retry; retries run on fixed VMs (see feed()).
    for vm, r in rn.items():
        if r is None and vm.startswith("rss-pool-"):
            for j in st.run.values():
                if j.get("vm") == vm and not j.get("preempted"): j["preempted"] = True; log("run marked preempted", vm, j.get("tag"))
    collect_direct(st)
    hidden = {k: v for k, v in st.run.items() if v.get("direct")}
    for k in hidden: del st.run[k]
    on(BVM)
    before = dict(st.run)
    svc.VM = "?"
    try:
        svc.collect(st, busy)
    finally:
        st.run.update(hidden)
    for sid, j in before.items():
        if sid in st.run: continue
        pre = bool(j.get("preempted")) and j.get("vm", "").startswith("rss-pool-")
        n = int(j["entry"].get("preempts", 0)) + (1 if pre else 0)
        if sid in st.want and st.want[sid].get("_retry"):          # svc requeued it for its one retry
            st.want[sid]["avoid_spot"] = True; st.want[sid]["preempts"] = n
            if pre and n <= 2: st.retried.pop(sid, None); log("preempted run requeued (retry not consumed, fixed VM next)", sid, j.get("vm"), j.get("tag"))
            else: log("retry goes to a fixed VM", sid)
        elif pre and n <= 2:                                        # svc gave up (INFRA FAIL): undo and requeue
            k = [i for i, m in enumerate(st.msgs) if m.get("t") == "result" and m.get("sid") == sid and m["row"][2] == "INFRA FAIL"]
            if k:
                st.msgs.pop(k[-1]); st.retried.pop(sid, None)
                st.want[sid] = dict(j["entry"], _retry=1, avoid_spot=True, preempts=n)
                log("preempted run: INFRA FAIL withdrawn, requeued on a fixed VM", sid, j.get("vm"), j.get("tag"), f"preempts={n}")
    for m in st.msgs:  # put the right VM in result rows
        if m["t"] == "result" and m["sid"] in before: m["row"][1] = before[m["sid"]].get("vm", "rss-fix-l4d")


def feed(st, rn):
    if not st.want: return
    if (D / "USE_LAST_VALID_GOAL").exists():  # PREPARED 2026-11-17: agent-path entries queued before the flag -> last valid goal (once)
        for s_, e_ in list(st.want.items()):
            if e_.get("sgoal") or e_.get("l2direct") or e_.get("agent") or e_.get("lg_checked"): continue
            e_["lg_checked"] = True
            try: lg, lwhy = last_valid_goal(s_, e_["kind"], str(e_.get("scene_md5", "")).split(":", 1)[-1])
            except Exception as ex: lg, lwhy = None, "error " + repr(ex)[:150]
            if lg: e_["sgoal"] = lg; log("sgoal (last valid goal: direct level1.py on Spot, no agent; queued entry)", s_, e_["kind"], lg["md5"][:8], lg["src"])
            else: log("sgoal skip (last valid goal; queued entry stays on the agent path)", s_, e_["kind"], lwhy[:300])
    for vm, (zone, c1, call) in VMS.items():
        if not rn.get(vm): continue
        n1, nall, sids = rn[vm]
        # ops 2026-11-15: direct level1.py runs are invisible to svc.running()'s pgrep (dq.py/el1job.py): count them from st.run
        nd = sum(1 for j in st.run.values() if j.get("direct") and j.get("vm") == vm)
        free = min(c1 - n1 - nd, call - nall - nd)
        def mins(e): return max(60, e.get("minutes", 30)) if e.get("_retry") else e.get("minutes", 30)
        if vm.startswith("rss-pool-") and free > 0:
            for s_, e_ in sorted([x for x in st.want.items() if x[1].get("l2direct") or x[1].get("sgoal")],
                                 key=lambda x: ("TARGETED" not in x[1]["fix_type"], x[1]["seq"])):
                if free <= 0: break
                if s_ in st.run or s_ in sids: continue
                if launch_direct(st, vm, s_, e_):
                    st.want.pop(s_); free -= 1; n1 += 1; nall += 1; rn[vm] = (n1, nall, sids | {s_})
                else:  # 2026-11-17 coordinator: a failed launch = runner gone/broken; stop trying it this pass (was: every entry x 20 s)
                    UNR[vm] = max(UNR.get(vm, 0), 3); log("skip runner for this pass after launch fail", vm); break
        if (D / "AGENT_PAUSE").exists():  # 2026-11-17: coordinator pause of the LLM-agent path (cost); direct runs continue
            continue
        order = sorted([x for x in st.want.items() if not x[1].get("l2direct") and not x[1].get("sgoal") and not (vm.startswith("rss-pool-") and x[1].get("avoid_spot"))],
                       key=lambda x: ("TARGETED" not in x[1]["fix_type"], x[1]["seq"]))
        for kind in ("rss", "eval"):
            if kind == "eval" and vm not in EVAL_VMS: continue
            groups = []
            for s, e in order:
                g = (mins(e), e.get("env", ""))
                if e["kind"] == kind and g not in groups: groups.append(g)
            for minutes, envs in groups:
                if free <= 0: break
                cand = [s for s, e in order if e["kind"] == kind and (mins(e), e.get("env", "")) == (minutes, envs)
                        and s not in st.run and s not in sids][:free]
                if not cand: continue
                on(vm, envs); la, busy, tag, out = svc.launch(st, cand, kind, minutes); on(BVM)
                if envs: log("launch env", vm, tag, envs)
                for s in busy: log("busy on vm (not launched there)", s, vm)
                if la is None: log("PROBLEM launch fail", vm, out[-200:].replace("\n", " ")); continue
                now = time.time()
                for s in la:
                    e = st.want.pop(s); st.run[s] = dict(entry=e, t=now, tag=tag, retry=bool(e.get("_retry")), vm=vm)
                if la: log("launch", vm, tag, kind, minutes, *la)
                free -= len(la)
                rn[vm] = (n1 + len(la), nall + len(la), sids | set(la))


# ---- user decision 2026-11-15 ~07:15Z: Level-2-only scenes count as L1 VALID, labelled L2_ONLY ---------------------------
# A re-score is L2_ONLY when the RELEASED task (NAS twin/task.json; eval: task_definition.json) has 0 L1 checks
# (success.checks empty) and some level2_checks_* (top level or under success) is non-empty, AND this run's
# level1_result.json (newer than launch) is stable, finite, has no joint breaks and no failing checks.
# Then: results row keeps the raw verdict but corrected_verdict=VALID, held_note=L2_ONLY; the status row is forced to
# l1_verdict=VALID, failure_class=L2_ONLY (never queued for fixing); flips.tsv gets a 5th column L2_ONLY.
# st.l2only {fid: sid} keeps the override on later status rebuilds; a later re-score that no longer qualifies drops it.
def l2only_check(sid, kind, launched_utc):
    rel = "task_definition.json" if kind == "eval" else "twin/task.json"
    try: t = json.load(open(f"{shim.NAS}/{sid}/{rel}"))
    except Exception as ex: return False, f"task unreadable ({rel})"
    suc = t.get("success") if isinstance(t.get("success"), dict) else {}
    if suc.get("checks"): return False, f"task has {len(suc['checks'])} L1 checks"
    l2 = {k: v for d in (t, suc) for k, v in d.items() if k.startswith("level2_checks") and v}
    if not l2: return False, "no level2_checks_*"
    B = f"gs://rss-frozen1000-sync/from_gcp/doability_level1/{sid}/doability"
    rc, out = rsh(BVM, f"gsutil ls -l '{B}/**level1_result.json' 2>/dev/null", 90)
    lim = launched_utc[:19] if launched_utc else ""
    cand = sorted((p[1], p[2]) for p in (l.split() for l in out.splitlines()) if len(p) == 3 and p[2].startswith("gs://"))
    cand = [c for c in cand if c[0][:19] >= lim] if lim else cand
    if not cand: return False, "no level1_result.json newer than launch"
    on(BVM); r = svc.bucket_json(cand[-1][1])
    if not isinstance(r, dict): return False, "level1_result unreadable"
    fails = [c for c in (r.get("checks") or []) if isinstance(c, dict) and c.get("pass") is False]
    if r.get("stable") is not True: return False, "level1 not stable"
    if r.get("finite") is False: return False, "level1 not finite"
    if r.get("joint_breaks"): return False, f"{len(r['joint_breaks'])} joint breaks"
    if r.get("failing") or fails: return False, "level1 has failing checks"
    return True, f"0 L1 checks, {sum(len(v) for v in l2.values())} L2 checks ({','.join(l2)}), level1 stable, no breaks/failures"


def update_sheets_l2(ids, st):
    """feeder3.update_sheets + the L2_ONLY override applied before the STATUS write and before queue_rule."""
    F = shim.F; import csv as _csv, fcntl, os, tempfile
    r = subprocess.run(["nice", "-n", "10", "python3", str(F.X / "status_rows.py"), *ids], capture_output=True, text=True)
    if r.returncode:
        F.log("status_rows error", r.stderr[-300:]); return
    rows = {d["id"]: d for d in json.loads(r.stdout)}
    for fid in set(rows) & set(getattr(st, "l2only", {})):
        rows[fid]["l1_verdict"] = "VALID"; rows[fid]["failure_class"] = "L2_ONLY"; rows[fid]["_queue"] = False
        log("L2_ONLY status override", fid)
    with open(F.STATUS_LK, "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        cur = list(_csv.DictReader(open(F.STATUS))); cols = list(cur[0].keys())
        n = 0
        for x in cur:
            if x["id"] in rows:
                for c in cols:
                    if c in rows[x["id"]]: x[c] = rows[x["id"]][c]
                n += 1
        fd, tmp = tempfile.mkstemp(dir=str(F.DESK), prefix=".frozen1000_L1_STATUS.", suffix=".tmp")
        with os.fdopen(fd, "w", newline="") as f:
            w = _csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(cur)
        os.chmod(tmp, 0o664); os.replace(tmp, F.STATUS)
        fcntl.flock(lk, fcntl.LOCK_UN)
    F.log("status rows updated", n)
    sys.path.insert(0, str(F.X)); import queue_rule
    sus = {(l.split("\t")[0], l.split("\t")[1]) for l in F.lines(F.X / "suspect_rows.tsv")}
    res = {q["frozen_id"]: q for q in _csv.DictReader(open(F.OUT)) if q.get("frozen_id") in rows and q["verdict"] != "INFRA FAIL"
           and (q["scene"], q["launched_utc"]) not in sus}
    landed = {i: (q["verdict"], (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(F.ts(q["finished"]))) if F.ts(q["finished"]) else q["finished"]),
                  rows[i]["l1_verdict"] == "VALID") for i, q in res.items()}
    append = [dict(id=i, family=d["_family"], failure_class=d["failure_class"], failure_detail=d["_qdet"], est_effort=d["_effort"], claimed_by="")
              for i, d in rows.items() if d["_queue"]]
    for c in queue_rule.apply(landed, append):
        F.log("queue", *c)
        with F._lk: open(F.X / "queue_changes.tsv", "a").write("\t".join(map(str, c)) + "\n")


def apply(st):
    """results/carried/deploy messages -> Desktop CSV, mirror, STATUS, queue, counts (as shim.pull)."""
    msgs, st.msgs = st.msgs, []
    if not msgs: return
    landed, fids = [], []
    for m in msgs:
        if m["t"] == "result":
            if m.get("direct"):
                st.l2only = getattr(st, "l2only", {})
                if m.get("l2ok"): st.l2only[m["fid"]] = m["sid"]; log("L2_ONLY", m["sid"], "l1direct")
                elif m["fid"] in st.l2only: st.l2only.pop(m["fid"]); log("L2_ONLY dropped", m["sid"], "l1direct not stable")
            elif m["row"][2] != "INFRA FAIL":
                try: ok, why = l2only_check(m["sid"], m["row"][15], str(m["row"][16]))
                except Exception as ex: ok, why = False, "error " + repr(ex)[:120]
                st.l2only = getattr(st, "l2only", {})
                if ok:
                    m["row"][10] = "VALID"; m["row"][11] = "L2_ONLY"; st.l2only[m["fid"]] = m["sid"]; log("L2_ONLY", m["sid"], m["row"][2], why)
                elif m["fid"] in st.l2only:
                    st.l2only.pop(m["fid"]); log("L2_ONLY dropped", m["sid"], why)
            shim.F.write_row(m["row"]); landed.append(m["sid"]); fids.append(m["fid"])
            if m["row"][2] == "GOAL VALID":  # ops step 7: L1 VALID -> L2 pool job (tools/l2_feeder.sh reads this)
                with open(D / "l2_feed.tsv", "a") as f: f.write(f"{svc.utc(time.time())}\t{m['sid']}\t{m['fid']}\n")
            st.c["rescored" if m["row"][2] != "INFRA FAIL" else "infra"] += 1
            log("result", m["sid"], m["row"][1], m["row"][2])
            if m["row"][2] == "INFRA FAIL": log("PROBLEM infra fail twice", m["sid"], m["row"][5][:150])
        elif m["t"] == "carried":
            fids.append(m["fid"]); st.c["carried"] += 1
        elif m["t"] == "deploy":
            log(f"DEPLOY {m['cls']}", m["file"], m["owner"], m["dutc"]); st.deploys.append(m)
    st.save()
    if fids:
        before = shim.status_verdicts(set(fids))
        try:
            if landed: shim.F.refresh_mirror(landed)
            update_sheets_l2(fids, st)   # = feeder3.update_sheets + L2_ONLY override
        except Exception as e:
            log("PROBLEM sheet update error", repr(e))
        after = shim.status_verdicts(set(fids))
        for i in set(fids):
            b, a = before.get(i, ""), after.get(i, "")
            if a != b and a in ("VALID", "NOT_VALID"):
                st.c["to_" + a.lower()] += 1
                src = "\tL2_ONLY" if a == "VALID" and i in getattr(st, "l2only", {}) else ""
                with open(D / "flips.tsv", "a") as f: f.write(f"{svc.utc(time.time())}\t{i}\t{b}\t{a}{src}\n")
                log("flip", i, b, "->", a)
    st.save()


def main():
    st = State(); log("orch start")
    _g = [k for k, e in st.want.items() if "GOAL_ADD (lastgoal" in str(e.get("fix_type", "")) + str(e.get("why", ""))]
    for k in _g: st.want.pop(k)
    if _g: log("dropped queued GOAL_ADD (lastgoal) re-scores (already verified):", len(_g)); st.save()
    last_rel = 0
    while True:
        if (D / "STOP").exists():
            log("STOP"); st.save(); return
        try:
            if time.time() - last_rel > (300 if getattr(st, "pend", None) else 700) or (D / "inject.tsv").exists() and len(open(D / "inject.tsv").readlines()) > getattr(st, "inj_n", 0):
                # 2026-11-17 coordinator: launch what's already staged BEFORE staging more (staging 120 blocked launches ~1 h)
                if st.want:
                    rn = running(); collect(st, rn); apply(st); feed(st, rn); st.save(); apply(st)
                releases(st); on(BVM); svc.ledger(st); last_rel = time.time()
            rn = running()
            collect(st, rn); apply(st)
            feed(st, rn); st.save(); apply(st)
            (D / "heartbeat").write_text(svc.utc(time.time()) + f" want={len(st.want)} run={len(st.run)} " + json.dumps(st.c) + "\n")
        except Exception as ex:
            import traceback; log("PROBLEM loop error", repr(ex), traceback.format_exc()[-600:].replace("\n", " | "))
        time.sleep(300)


if __name__ == "__main__":
    main()
