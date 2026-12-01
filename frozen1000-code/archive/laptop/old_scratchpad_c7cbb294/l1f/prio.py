"""Priority Level 1 for two RSS rebuilds (2026-11-13). Waits until feeder2 is resumed (not SIGSTOPped) and has just
finished a feed phase (log quiet 20 s after a write), then launches the scenes on VMs with free Level 1 capacity
(same caps, same remote count as feeder2), waits for their result.json in the bucket, appends rows to the rest CSV
while feeder2 sleeps, and prints the verdicts."""
import json, os, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import feeder2 as F
from tsuspect import fetch as md_fetch, suspect as md_suspect

SIDS = [l.strip() for l in open(Path(__file__).resolve().parent / "prio_sids.txt") if l.strip()]  # launch order
import fcntl
RERUN = {"openaoe__raw_019fef18-e4f2-4598-8360-333686684785_seg_2__t0000": "rss-fix-l4d"}  # fresh run after the region hotfix; not on the VM holding the old result
DEDUPE = {l.strip() for l in open(Path(__file__).resolve().parent / "prio_dedupe.txt") if l.strip()}  # also in feeder2 l1r queue
D = Path(__file__).resolve().parent; LOGF = D / "feeder2.log"; OUT = F.DESK / "doability_l1_rest_results.csv"


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def feeder_pid():
    r = subprocess.run(["pgrep", "-xf", "python3 feeder2.py"], capture_output=True, text=True).stdout.split()
    return r[0] if r else None


def stopped(pid):
    try:
        return open(f"/proc/{pid}/stat").read().split(")")[1].split()[0] in ("T", "t")
    except Exception:
        return False


def quiet_window():
    """feeder2 wrote 20-120 s ago (it is in its 180 s sleep), or has been silent > 400 s."""
    while True:
        age = time.time() - LOGF.stat().st_mtime
        if 20 <= age <= 120 or age > 400:
            return
        time.sleep(5)


def main():
    while True:
        p = feeder_pid()
        if p and not stopped(p):
            break
        time.sleep(30)
    say("feeder2 resumed")
    todo = list(SIDS); where = {}; launched_at = {}
    staged_ok = lambda: {l.split()[1] for l in open(D / "priority_staged.log") if l.startswith("ok ")}
    while todo:
        quiet_window()
        st = staged_ok()
        f2 = {l.split("\t")[0]: l.split("\t")[1] for l in open(D.parent / "l1r" / "assigned.tsv")} if (D.parent / "l1r" / "assigned.tsv").exists() else {}
        for s in [s for s in todo if s in DEDUPE and s in f2]:
            todo.remove(s); where[s] = f2[s]; say("feeder2 already assigned", s, f2[s])
        if not todo: break
        ready = [s for s in todo if s in st]
        if not ready:
            time.sleep(30); continue
        todo = ready + [s for s in todo if s not in st]
        for vm, (z, cap) in F.VMS.items():
            if not todo or todo[0] not in staged_ok():
                break
            rc, out = F.ssh(vm, 'pgrep -fa "[d]q.py .*--level level1|[e]l1job.py" ; echo __END')
            if rc or "__END" not in out:
                continue
            n = len([l for l in out.splitlines() if ("--level level1" in l or "el1job.py" in l) and "dqq.py" not in l and "pgrep" not in l and "python" in l])
            free = cap - n
            if free <= 0:
                continue
            if todo[0] in RERUN and RERUN[todo[0]] == vm:
                continue
            batch = []
            while todo and len(batch) < free and not (todo[0] in RERUN and RERUN[todo[0]] == vm):
                batch.append(todo.pop(0))
            tag = f"{vm.split('-')[-1]}_prio{int(time.time()) % 10000}"
            cmd = (f"cd ~/rss && printf '%s\\n' {' '.join(batch)} > l1f_{tag}.txt && (setsid nohup ~/rss/robosimstudio/.venv/bin/python dqq.py "
                   f"l1f_{tag}.txt --keys ~/.claude-rss/k1.env,~/.claude-rss/k2.env --slots {len(batch)} --port-base 8290 --minutes 30 "
                   f"--level level1 > dqq_l1f_{tag}.log 2>&1 < /dev/null &) ; echo LAUNCHED")
            rc, o = F.ssh(vm, cmd)
            if "LAUNCHED" in o:
                for s in batch: where[s] = vm; launched_at[s] = time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime(time.time() - 60))
                say("launched", vm, tag, *batch)
            else:
                todo = batch + todo
    t0 = time.time(); results = {}
    while len(results) < len(SIDS) and time.time() - t0 < 5 * 3600:
        time.sleep(60)
        for s in SIDS:
            if s in results:
                continue
            r = F.bucket_result(s)
            if r and (r.get("started") or "") >= launched_at.get(s, "2026-11-13") and r.get("verdict_line"):
                results[s] = r
                say("RESULT", s, where.get(s), r.get("verdict_line"), "held" if r.get("held") else "", "blocked", (r.get("tool_calls") or {}).get("blocked"))
                if s in DEDUPE:  # so dqq skips it wherever feeder2 later assigns it (no second paid session)
                    for vm in F.VMS:
                        if vm != where.get(s):
                            F.ssh(vm, f"[ -f ~/rss/doab_level1/{s}/result.json ] || (mkdir -p ~/rss/doab_level1/{s} && gcloud storage cp "
                                      f"gs://rss-frozen1000-sync/from_gcp/doability_level1/{s}/result.json ~/rss/doab_level1/{s}/result.json)")
                    say("propagated result.json", s)
    quiet_window()
    lk = open(OUT, "a"); fcntl.flock(lk, fcntl.LOCK_EX)
    for s, r in results.items():
        vl = r.get("verdict_line", "")
        if s in RERUN:
            F.write_row(dict(out=F.DESK / "doability_l1_flagged389_results.csv", cols=F.BASE), [s, where.get(s), F.verdict_of(vl), r.get("held"),
                        (r.get("tool_calls") or {}).get("blocked", "?"), vl, round(sum((x.get("cost_usd") or 0) for x in r.get("agent_runs") or []), 3),
                        r.get("finished"), *md_suspect(md_fetch(s)), "", "fresh run after region hotfix (supersedes the earlier row)"])
            continue
        F.write_row(dict(out=OUT, cols=F.REST), [s, where.get(s), F.verdict_of(vl), r.get("held"), (r.get("tool_calls") or {}).get("blocked", "?"), vl,
                    round(sum((x.get("cost_usd") or 0) for x in r.get("agent_runs") or []), 3), r.get("finished"), *md_suspect(md_fetch(s)),
                    "", ("priority run (cable; rod entity.py 71571ad4 deployed)" if s in DEDUPE else "priority run (staging retry: NAS folder had moved to Usable_Scenes_1278)"), "", ""])
    fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
    say("rows appended", len(results))


if __name__ == "__main__":
    main()
