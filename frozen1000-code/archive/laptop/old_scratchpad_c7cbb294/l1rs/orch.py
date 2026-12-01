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

VMS = {"rss-fix-l4e": ("asia-southeast1-c", 3, 6), "rss-fix-l4d": ("asia-southeast1-c", 4, 7), "rss-fix-l4k": ("asia-southeast1-c", 3, 5), "rss-fix-l4f": ("asia-southeast1-c", 2, 3),
       "rss-fix-l4b": ("asia-southeast1-a", 2, 4), "rss-fix-l4": ("asia-southeast1-a", 2, 4)}  # (zone, L1 cap, all cap); order = preference (coordinator: bulk on l4e/l4d; 16-core l4/l4b max 2)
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


def enqueue(st, sid, fid, rel, ft, kind, md5, old, reason, seq=None):
    if seq is None: st.seq += 1; seq = st.seq
    e = dict(seq=seq, sid=sid, fid=fid, rel_utc=rel, fix_type=ft, kind=kind, scene_md5=md5, old_verdict=old, reason=reason)
    if ft.startswith("TARGETED"): e.update(INJ_OPTS.pop(sid, {}))
    if kind == "rss" and not md5.startswith("forced:"):
        on(BVM); v = svc.bucket_json(f"{svc.STAGED}/{sid}/VERIFY.json")
        la = (v or {}).get("L1_after") or {}
        if v and v.get("scene_usda_md5") == md5 and isinstance(la.get("pass"), bool):
            st.emit(t="carried", sid=sid, fid=fid, seq=seq, pass_=la["pass"]); log("carried (VERIFY md5 match)", sid, la["pass"]); st.want.pop(sid, None); return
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
    pend = [tuple(x) for x in getattr(st, "pend", [])]; ps = {x[0] for x in pend}
    todo = pend + [x for x in todo if x[0] not in ps]
    todo.sort(key=lambda x: 0 if x[2].startswith("TARGETED") else 1)
    st.pend = [list(x) for x in todo[12:]]; todo = todo[:12]
    if st.pend: log("staging capped: 12 this pass,", len(st.pend), "carried to next pass")
    old = shim.status_verdicts({x[1] for x in todo})
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as ex:  # at most 3 uploads at once
        staged = list(ex.map(lambda x: (x, shim.stage(x[0])), todo))
    for (sid, fid, ft, t), r in staged:
        if r: enqueue(st, sid, fid, t, ft, r[0], ("forced:" + r[1]) if ft.startswith("TARGETED") else r[1], old.get(fid, ""),
                      (ft if ft.startswith("TARGETED") else f"release {ft}") + f" {t}")
    st.save()


def running():
    res = {}
    for vm in VMS:
        on(vm); n1, nall, sids = svc.running()
        res[vm] = None if n1 is None else (n1, nall, sids)
        if n1 is None: log("PROBLEM ssh/pgrep failed", vm)
    return res


def collect(st, rn):
    busy = set()
    for vm, r in rn.items():
        busy |= r[2] if r else {s for s, j in st.run.items() if j.get("vm", "rss-fix-l4d") == vm}
    on(BVM)
    before = dict(st.run)
    svc.VM = "?"
    svc.collect(st, busy)
    for m in st.msgs:  # put the right VM in result rows
        if m["t"] == "result" and m["sid"] in before: m["row"][1] = before[m["sid"]].get("vm", "rss-fix-l4d")


def feed(st, rn):
    if not st.want: return
    for vm, (zone, c1, call) in VMS.items():
        if not rn.get(vm): continue
        n1, nall, sids = rn[vm]
        free = min(c1 - n1, call - nall)
        def mins(e): return max(60, e.get("minutes", 30)) if e.get("_retry") else e.get("minutes", 30)
        order = sorted(st.want.items(), key=lambda x: ("TARGETED" not in x[1]["fix_type"], x[1]["seq"]))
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


def apply(st):
    """results/carried/deploy messages -> Desktop CSV, mirror, STATUS, queue, counts (as shim.pull)."""
    msgs, st.msgs = st.msgs, []
    if not msgs: return
    landed, fids = [], []
    for m in msgs:
        if m["t"] == "result":
            shim.F.write_row(m["row"]); landed.append(m["sid"]); fids.append(m["fid"])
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
            shim.F.update_sheets(fids)
        except Exception as e:
            log("PROBLEM sheet update error", repr(e))
        after = shim.status_verdicts(set(fids))
        for i in set(fids):
            b, a = before.get(i, ""), after.get(i, "")
            if a != b and a in ("VALID", "NOT_VALID"):
                st.c["to_" + a.lower()] += 1
                with open(D / "flips.tsv", "a") as f: f.write(f"{svc.utc(time.time())}\t{i}\t{b}\t{a}\n")
                log("flip", i, b, "->", a)
    st.save()


def main():
    st = State(); log("orch start")
    last_rel = 0
    while True:
        if (D / "STOP").exists():
            log("STOP"); st.save(); return
        try:
            if time.time() - last_rel > (300 if getattr(st, "pend", None) else 700) or (D / "inject.tsv").exists() and len(open(D / "inject.tsv").readlines()) > getattr(st, "inj_n", 0):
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
