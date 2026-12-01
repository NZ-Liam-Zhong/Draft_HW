"""Level 1 re-run feeder (2026-11-13), a copy of feeder2.py with new batches only. ONE long-lived process:
stages the current released NAS versions (FROZEN1000_PATHS.csv) to the bucket through a VM, feeds the VMs under
feeder2's caps/slots, collects results into a NEW CSV and updates the Desktop status sheet + fix queue.
Batches (state dirs under scratchpad/l1x/: all.txt, staged.log, assigned.tsv, done.txt, retried.txt):
  l1x_rss   RSS-format scenes (dq.py --level level1)       -> ~/Desktop/doability_l1_rerun_20261113_results.csv
  l1x_eval  eval-package scenes (el1job.py in ~/rss/l1eval) -> same CSV
Differences from feeder2 (re-runs of scenes that already ran):
  - staging: tar from the NAS over ssh into STAGE_VM (no laptop gcloud/hashing), then a mirrored gcloud rsync
    (process_count=1) to to_gcp/doability/SID, so files dropped by a release do not linger; at most 3 at once.
  - before a launch the VM's old Level 1 state for the scene (work dir with result.json, which dqq/el1job would skip
    on; the old twin/isaac copies dq.py would reuse) is moved to ~/rss/l1x_prerun/<ts>/; a scene some other process
    on that VM is using (pgrep -f SID) is not launched there.
  - a bucket result.json only counts when it started after our launch (the old run's result.json is still there).
  - no refresh(): an old corrected.json in the bucket belongs to the old run, not this one."""
import csv, fcntl, json, os, subprocess, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from tsuspect import fetch as md_fetch, suspect as md_suspect

SP = Path(__file__).resolve().parent.parent
X = SP / "l1x"
P = "domino-514406"
VMS = {"rss-fix-l4": ("asia-southeast1-a", 2), "rss-fix-l4b": ("asia-southeast1-a", 2),
       "rss-fix-l4d": ("asia-southeast1-c", 5), "rss-fix-l4e": ("asia-southeast1-c", 5), "rss-fix-l4f": ("asia-southeast1-c", 5)}  # = feeder2
SLOTS = {"rss-fix-l4": 4, "rss-fix-l4b": 4, "rss-fix-l4d": 8, "rss-fix-l4e": 8, "rss-fix-l4f": 8}  # = feeder2
EVAL_VMS = {"rss-fix-l4d", "rss-fix-l4e", "rss-fix-l4f"}
STAGE_VM = "rss-fix-l4"
BUCKET = "gs://rss-frozen1000-sync/from_gcp/doability_level1"
NAS = "/mnt/nas/Finished_Scenes/Usable_Scenes_1278"
DESK = Path.home() / "Desktop"
OUT = DESK / "doability_l1_rerun_20261113_results.csv"
COLS = ["scene", "vm", "verdict", "held", "blocked_calls", "doability_l1_first_line", "cost_usd", "finished",
        "toolkit_suspect", "toolkit_snippet", "corrected_verdict", "held_note", "unmodelled_mechanisms", "n_numeric_checks",
        "frozen_id", "kind", "launched_utc", "old_verdict", "rerun_reason"]
BATCHES = [dict(name="l1x_rss", dir=X / "l1x_rss", kind="rss", list="rerun_full_agent.snapshot.txt", kinds="kinds.tsv"),
           dict(name="l1x_eval", dir=X / "l1x_eval", kind="eval", list="rerun_full_agent.snapshot.txt", kinds="kinds.tsv"),
           # eval results from l1x_eval scored a reconverted task (suspect): re-run with the package's own task/info
           dict(name="l1x_evalfix", dir=X / "l1x_evalfix", kind="eval", list="evalfix_list.tsv", kinds="kinds_evalfix.tsv"),
           # l1x2 (coordinator, 2026-11-13): toner-seat re-releases + staleness audit (FILM release after the run); list in priority order
           dict(name="l1x2_rss", dir=X / "l1x2_rss", kind="rss", list="l1x2_list.tsv", kinds="kinds2.tsv"),
           # NOT SHOWN results where Isaac was slot-starved/squeezed: 60 min budget; no Isaac level1_result from this run = infra
           dict(name="l1x_ns", dir=X / "l1x_ns", kind="rss", list="ns_list.tsv", kinds="kinds_ns.tsv", minutes=60, need_isaac=True)]
VERDICTS = ["GOAL INVALID", "GOAL VALID", "CHECK DEFECT", "SCENE DEFECT", "NOT SHOWN", "UNSTABLE", "NOT APPLICABLE"]
GRACE = 600
LOG = X / "feeder3.log"
STATUS = DESK / "frozen1000_L1_STATUS.csv"; STATUS_LK = DESK / ".frozen1000_L1_STATUS.csv.lock"
QUEUE = DESK / "frozen1000_fix_queue.csv"; QUEUE_LK = DESK / ".frozen1000_fix_queue.csv.lock"
_lk = threading.Lock()


def log(*a):
    with _lk, open(LOG, "a") as f:
        f.write(time.strftime("%H:%M:%S ") + " ".join(map(str, a)) + "\n")


def host(vm):
    return f"{vm}.{VMS[vm][0]}.{P}"


def ssh(vm, cmd, t=120, stdin=None):
    try:
        r = subprocess.run(["timeout", str(t), "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", host(vm), cmd],
                           input=stdin, capture_output=True, text=True, timeout=t + 10)
        return r.returncode, r.stdout
    except Exception as e:
        return 1, str(e)


def lines(p):
    return [l.rstrip("\n") for l in open(p)] if p.exists() else []


def ts(s):
    try:
        return datetime.strptime(s, "%Y-%m-%dT%H:%M:%S%z").timestamp()
    except Exception:
        return None


def bucket_result(sid):
    rc, out = ssh("rss-fix-l4d", f"gcloud storage cat {BUCKET}/{sid}/result.json", 60)
    try:
        return json.loads(out) if rc == 0 else None
    except Exception:
        return None


def isaac_ran(sid, t):
    """a level1_result.json written by this run (after launch time t) exists in the bucket"""
    rc, out = ssh("rss-fix-l4d", f"gcloud storage ls -l '{BUCKET}/{sid}/doability/**level1_result.json'", 90)
    st = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t - 120))
    return any(len(l.split()) == 3 and l.split()[1] >= st for l in out.splitlines())


def infra_fail(res):
    runs = res.get("agent_runs") or []
    if not runs: return True
    if res.get("verdict_line", "").startswith("(no "):
        return bool(runs[-1].get("is_error")) and not runs[-1].get("timed_out")
    return False


def verdict_of(vl):
    u = vl.upper()
    return next((x for x in VERDICTS if u.startswith(x)), None) or next((x for x in VERDICTS if x in u), "OTHER")


def write_row(row):
    with _lk:
        new = not OUT.exists()
        with open(OUT, "a", newline="") as f:
            w = csv.writer(f)
            if new: w.writerow(COLS)
            w.writerow(row + [""] * (len(COLS) - len(row)))


# ---------------- staging (thread pool of 3, inside this process) ----------------
EXCL = ["--exclude=*.pre_*", "--exclude=_*", "--exclude=.DS_Store"]  # same filter as l1f/stage.sh


def stage_one(sid, b):
    remote = (f"set -e; D=~/l1x_stage; mkdir -p $D; rm -rf $D/{sid}; tar -xf - -C $D; "
              f"export CLOUDSDK_STORAGE_PROCESS_COUNT=1 CLOUDSDK_STORAGE_THREAD_COUNT=4; "
              f"gcloud storage rsync -r --delete-unmatched-destination-objects $D/{sid} gs://rss-frozen1000-sync/to_gcp/doability/{sid} >/dev/null 2>&1; "
              f"rm -rf $D/{sid}; echo STAGED_OK")
    for attempt in (1, 2):
        t0 = time.time()
        tar = subprocess.Popen(["nice", "-n", "19", "tar", "-C", NAS, "-cf", "-", *EXCL, sid], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        r = subprocess.run(["nice", "-n", "19", "timeout", "3600", "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "-o", "Compression=no",
                            host(STAGE_VM), remote], stdin=tar.stdout, capture_output=True, text=True)
        tar.stdout.close(); terr = tar.stderr.read().decode(errors="replace"); tar.wait()
        if r.returncode == 0 and "STAGED_OK" in r.stdout and tar.returncode == 0:
            with _lk: open(b["dir"] / "staged.log", "a").write(f"ok {sid}\n")
            log(b["name"], "staged", sid, f"{time.time() - t0:.0f}s")
            return True
        log(b["name"], "stage fail", sid, f"attempt {attempt}", tar.returncode, r.returncode, (terr + r.stderr)[-200:].replace("\n", " "))
        time.sleep(30)
    with _lk: open(b["dir"] / "staged.log", "a").write(f"FAIL {sid}\n")
    return False


def stager(order, todo_batches):
    with ThreadPoolExecutor(3) as ex:  # at most 3 uploads at once
        list(ex.map(lambda sb: stage_one(*sb), order))
    for b in todo_batches:
        with _lk: open(b["dir"] / "staged.log", "a").write("runner done\n")
    log("stager done")


# ---------------- launch (old state moved aside first) ----------------
def prep_and_launch(vm, b, batch, tag):
    """One ssh: move each scene's old Level 1 state aside unless another process uses the scene, then launch the rest.
    The script travels on stdin, so pgrep -f SID never matches this shell's own command line."""
    live = "~/rss/robosimstudio/examples/live/twins"
    sc = ["set -u", f"A=~/rss/l1x_prerun/{tag}_$(date +%s)", "OK=''"]
    for s in batch:
        sc.append(f"if pgrep -f '{s}' >/dev/null; then echo BUSY {s}; else mkdir -p $A/{s}; "
                  f"for d in ~/rss/doab_level1/{s} {live}/{s}__level1 {live}/{s}__isaac ~/rss/l1eval/work/{s}; do "
                  f"[ -e $d ] && mv $d $A/{s}/; done; OK=\"$OK {s}\"; fi")
    if b["kind"] == "rss":
        sc.append(f"[ -n \"$OK\" ] && cd ~/rss && printf '%s\\n' $OK > l1x_{tag}.txt && (setsid nohup ~/rss/robosimstudio/.venv/bin/python dqq.py "
                  f"l1x_{tag}.txt --keys ~/.claude-rss/k1.env,~/.claude-rss/k2.env --slots $(echo $OK | wc -w) --port-base {8000 + (int(tag.split('_')[-1]) * 8) % 200} "
                  f"--minutes {b.get('minutes', 30)} --level level1 > dqq_l1x_{tag}.log 2>&1 < /dev/null &)")
    else:
        sc.append("mkdir -p ~/rss/l1eval; i=0; for s in $OK; do k=k$(( (i % 2) + 1 )); "
                  f"(setsid nohup ~/rss/robosimstudio/.venv/bin/python ~/rss/l1eval/tools/pt_el1job.py $s --key ~/.claude-rss/$k.env "
                  f"--level level1 --package-task > ~/rss/l1eval/el1_l1x_{tag}_$i.log 2>&1 < /dev/null &); i=$((i+1)); done")
    sc.append("echo LAUNCHED $OK")
    rc, out = ssh(vm, "bash -s", 180, stdin="\n".join(sc) + "\n")
    busy = [l.split()[1] for l in out.splitlines() if l.startswith("BUSY ")]
    la = [l for l in out.splitlines() if l.startswith("LAUNCHED")]
    return (la[0].split()[1:] if la else None), busy, out


# ---------------- status sheet / fix queue ----------------
MIRROR = SP / "bucket" / "l1"
MFILES = ["result.json", "corrected.json", "doability/DOABILITY_L1.md", "doability/goal.json",
          "doability/level1/level1_result.json", "doability/start/measure_start.json"]


def refresh_mirror(sids):
    """The local bucket mirror build.py reads (bucket/l1/SID): replace these scenes' copies with the bucket's now."""
    for s in sids:
        cmd = (f"d=$(mktemp -d); for f in {' '.join(MFILES)}; do mkdir -p $d/{s}/$(dirname $f); "
               f"gcloud storage cp {BUCKET}/{s}/$f $d/{s}/$f >/dev/null 2>&1; done; tar -C $d -cf - {s} | base64 -w0; rm -rf $d")
        rc, out = ssh("rss-fix-l4d", cmd, 180)
        if rc or not out.strip():
            log("mirror fetch failed", s); continue
        tmp = Path(tempfile.mkdtemp(dir=SP / "bucket"))
        subprocess.run(["bash", "-c", f"base64 -d | tar -xf - -C {tmp}"], input=out.strip(), text=True)
        if (tmp / s / "result.json").exists():
            old = MIRROR / s
            if old.exists():
                (SP / "bucket" / "l1_prel1x").mkdir(exist_ok=True)
                old.rename(SP / "bucket" / "l1_prel1x" / f"{s}.{int(time.time())}")
            subprocess.run(["find", str(tmp / s), "-type", "d", "-empty", "-delete"])
            (tmp / s).rename(old)
        subprocess.run(["rm", "-rf", str(tmp)])


def update_sheets(ids):
    r = subprocess.run(["nice", "-n", "10", "python3", str(X / "status_rows.py"), *ids], capture_output=True, text=True)
    if r.returncode:
        log("status_rows error", r.stderr[-300:]); return
    rows = {d["id"]: d for d in json.loads(r.stdout)}
    with open(STATUS_LK, "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        cur = list(csv.DictReader(open(STATUS))); cols = list(cur[0].keys())
        n = 0
        for x in cur:
            if x["id"] in rows:
                for c in cols:
                    if c in rows[x["id"]]: x[c] = rows[x["id"]][c]
                n += 1
        fd, tmp = tempfile.mkstemp(dir=str(DESK), prefix=".frozen1000_L1_STATUS.", suffix=".tmp")
        with os.fdopen(fd, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(cur)
        os.chmod(tmp, 0o664); os.replace(tmp, STATUS)
        fcntl.flock(lk, fcntl.LOCK_UN)
    log("status rows updated", n)
    import sys; sys.path.insert(0, str(X)); import queue_rule
    sus = {(l.split("\t")[0], l.split("\t")[1]) for l in lines(X / "suspect_rows.tsv")}
    res = {r["frozen_id"]: r for r in csv.DictReader(open(OUT)) if r.get("frozen_id") in rows and r["verdict"] != "INFRA FAIL"
           and (r["scene"], r["launched_utc"]) not in sus}
    landed = {i: (r["verdict"], (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts(r["finished"]))) if ts(r["finished"]) else r["finished"]),
                  rows[i]["l1_verdict"] == "VALID") for i, r in res.items()}
    append = [dict(id=i, family=d["_family"], failure_class=d["failure_class"], failure_detail=d["_qdet"], est_effort=d["_effort"], claimed_by="")
              for i, d in rows.items() if d["_queue"]]
    changes = queue_rule.apply(landed, append)
    for c in changes:
        log("queue", *c)
        with _lk: open(X / "queue_changes.tsv", "a").write("\t".join(map(str, c)) + "\n")


# ---------------- main loop ----------------
def main():
    meta = {}
    for b in BATCHES:
        bl = []
        for l in lines(X / b["list"]):
            sid, fid, ov, why = l.split("\t"); meta[sid] = (fid, ov, why); bl.append(sid)
        kinds = {l.split("\t")[0]: l.split("\t")[1] for l in lines(X / b["kinds"])}
        d = b["dir"]; d.mkdir(parents=True, exist_ok=True)
        if not (d / "all.txt").exists():
            (d / "all.txt").write_text("".join(s + "\n" for s in bl if kinds.get(s) == b["kind"]))
        b["all"] = [l.strip() for l in open(d / "all.txt") if l.strip()]
        b["assigned"] = {}
        for l in lines(d / "assigned.tsv"):
            s, vm, tag, t = l.split("\t"); b["assigned"][s] = (vm, tag, float(t))
        b["retried"] = set(lines(d / "retried.txt")); b["done"] = set(lines(d / "done.txt"))
    # staging order: interleave the two batches so both kinds start early
    st0 = {b["name"]: {l.split()[1] for l in lines(b["dir"] / "staged.log") if l.startswith("ok ")} for b in BATCHES}
    order = []
    rss, ev = [(s, BATCHES[0]) for s in BATCHES[0]["all"]], [(s, BATCHES[1]) for s in BATCHES[1]["all"]]
    while rss or ev:
        for lst in (rss, rss, ev):
            if lst: order.append(lst.pop(0))
    for b in BATCHES[2:]:
        order += [(s, b) for s in b["all"]]
    todo_b = [b for b in BATCHES if "runner done" not in "\n".join(lines(b["dir"] / "staged.log"))]
    order = [(s, b) for s, b in order if b in todo_b and s not in st0[b["name"]] and s not in b["done"]]
    if todo_b:
        threading.Thread(target=stager, args=(order, todo_b), daemon=True).start()
    ctr_p = X / "ctr.txt"; ctr = int(ctr_p.read_text()) if ctr_p.exists() else 0
    busy_skip = {}  # sid -> set of VMs where another process used the scene
    while True:
        if (X / "STOP").exists():
            log("STOP file"); return
        running = {}; alln = {}
        for vm in VMS:
            rc, out = ssh(vm, 'pgrep -fa "[d]q.py .*--level level1|[e]l1job.py" ; echo __ALL $(pgrep -fa "[d]q.py |[e]l1job.py" | grep -c python) ; echo __END')
            if rc or "__END" not in out:
                log("ssh fail", vm, rc); running[vm] = None; continue
            alln[vm] = int(([l.split()[1] for l in out.splitlines() if l.startswith("__ALL")] or ["0"])[0])
            running[vm] = [l for l in out.splitlines() if ("--level level1" in l or "el1job.py" in l)
                           and "dqq.py" not in l and "pgrep" not in l and "python" in l]
        run_sids = set()
        for ls in running.values():
            for l in ls or []:
                k = "dq.py " if "dq.py " in l else "el1job.py "
                run_sids.add(l.split(k, 1)[1].split()[0])
        landed = []
        for b in BATCHES:
            d = b["dir"]
            for s, (vm, tag, t) in list(b["assigned"].items()):
                if s in b["done"] or s in run_sids or running.get(vm) is None:
                    continue
                res = bucket_result(s)
                if res and (ts(res.get("started", "")) or 0) < t - 120:
                    res = None  # the old run's result.json: ours has not landed
                fid, ov, why = meta.get(s, ("", "", ""))
                if res and not infra_fail(res) and b.get("need_isaac") and not isaac_ran(s, t):
                    log(b["name"], "Isaac never finished", s, vm, verdict_of(res.get("verdict_line", "")))
                    res = dict(res, verdict_line="(Isaac never finished) " + res.get("verdict_line", ""), _no_isaac=True)
                if res and not infra_fail(res) and not res.get("_no_isaac"):
                    vl = res.get("verdict_line", "")
                    blk = (res.get("tool_calls") or {}).get("blocked", "?")
                    scripted = any(r.get("scripted") for r in res.get("agent_runs") or [])
                    sus = (0, "") if scripted else md_suspect(md_fetch(s))
                    write_row([s, vm, verdict_of(vl), res.get("held"), blk, vl,
                               round(sum((r.get("cost_usd") or 0) for r in res.get("agent_runs") or []), 3), res.get("finished"),
                               *sus, "", "", res.get("unmodelled_mechanisms", ""), res.get("n_numeric_checks", ""),
                               fid, b["kind"], time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t)), ov, why])
                    b["done"].add(s); open(d / "done.txt", "a").write(s + "\n"); landed.append(s)
                    log(b["name"], "result", s, vm, verdict_of(vl), "HELD" if res.get("held") else "")
                elif time.time() - t > GRACE:
                    if s in b["retried"]:
                        write_row([s, vm, "INFRA FAIL", (res or {}).get("held", ""), "", (res or {}).get("verdict_line", "(no new result.json)"),
                                   "", "", "", "", "", "", "", "", fid, b["kind"], time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t)), ov, why])
                        b["done"].add(s); open(d / "done.txt", "a").write(s + "\n"); log(b["name"], "infra fail twice", s, vm)
                    else:
                        b["retried"].add(s); open(d / "retried.txt", "a").write(s + "\n"); del b["assigned"][s]
                        log(b["name"], "requeue (infra)", s, vm, "result" if res else "no result")
            with open(d / "assigned.tsv", "w") as f:
                for s, (vm, tag, t) in b["assigned"].items(): f.write(f"{s}\t{vm}\t{tag}\t{t}\n")
        if landed:
            try:
                refresh_mirror(landed)
                update_sheets([meta[s][0] for s in landed if s in meta])
            except Exception as e:
                log("sheet update error", repr(e))
        # feed: batches in order; each VM gets (cap - running) new sessions (feeder2 caps)
        for b in BATCHES:  # a scene busy on every eligible VM: try them all again next time
            elig = EVAL_VMS if b["kind"] == "eval" else set(VMS)
            for s in b["all"]:
                if s in busy_skip and elig <= busy_skip[s]:
                    log(b["name"], "busy on every eligible vm; retrying all", s); del busy_skip[s]
        free = {vm: min(VMS[vm][1] - len(running[vm]), SLOTS[vm] - alln.get(vm, 0)) if running.get(vm) is not None else 0 for vm in VMS}
        for b in BATCHES:
            st = {l.split()[1] for l in lines(b["dir"] / "staged.log") if l.startswith("ok ")}
            queue = [s for s in b["all"] if s in st and s not in b["assigned"] and s not in b["done"]]
            for vm in VMS:
                if not queue or free[vm] <= 0 or (b["kind"] == "eval" and vm not in EVAL_VMS):
                    continue
                cand = [s for s in queue if vm not in busy_skip.get(s, ())]
                batch = cand[:free[vm]]
                if not batch:
                    continue
                queue = [s for s in queue if s not in batch]
                ctr += 1; ctr_p.write_text(str(ctr)); tag = f"{vm.split('-')[-1]}_{ctr:03d}"
                launched, busy, out = prep_and_launch(vm, b, batch, tag)
                for s in busy:
                    busy_skip.setdefault(s, set()).add(vm); log(b["name"], "busy on vm (not launched there)", s, vm)
                if launched is not None:
                    now = time.time(); free[vm] -= len(launched)
                    for s in launched:
                        b["assigned"][s] = (vm, tag, now); open(b["dir"] / "assigned.tsv", "a").write(f"{s}\t{vm}\t{tag}\t{now}\n")
                    if launched: log(b["name"], "launch", vm, tag, *launched)
                    queue = [s for s in batch if s not in launched] + queue
                else:
                    log(b["name"], "launch fail", vm, out[-200:].replace("\n", " ")); queue = batch + queue
        alive = False
        for b in BATCHES:
            left = [s for s in b["all"] if s not in b["done"]]
            st = {l.split()[1] for l in lines(b["dir"] / "staged.log") if l.startswith("ok ")}
            runner_done = "runner done" in "\n".join(lines(b["dir"] / "staged.log"))
            if left and ([s for s in left if s in b["assigned"]] or [s for s in left if s in st] or not runner_done):
                alive = True
        if not alive:
            log("all done"); return
        time.sleep(180)


if __name__ == "__main__":
    main()
