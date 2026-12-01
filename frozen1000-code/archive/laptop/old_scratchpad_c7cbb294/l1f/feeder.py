"""Level 1 feeder for the flagged-389 batch (2026-11-12). Every 3 min:
 - per VM: count running Level 1 dq.py sessions (remote pgrep), top up to the cap with staged scenes via a small dqq batch
 - collect result.json from gs://.../from_gcp/doability_level1/<sid>/ for assigned scenes -> results CSV
 - a scene that is no longer running and has no result (or a driver error) is re-queued once
State in this folder: assigned.tsv (sid vm tag time), retried.txt, done.txt."""
import csv, json, os, re, subprocess, time
from pathlib import Path

D = Path(__file__).resolve().parent
P = "domino-514406"
VMS = {"rss-fix-l4": ("asia-southeast1-a", 1), "rss-fix-l4b": ("asia-southeast1-a", 1),
       "rss-fix-l4d": ("asia-southeast1-c", 3), "rss-fix-l4e": ("asia-southeast1-c", 3), "rss-fix-l4f": ("asia-southeast1-c", 3)}
BUCKET = "gs://rss-frozen1000-sync/from_gcp/doability_level1"
OUT = Path.home() / "Desktop" / "doability_l1_flagged389_results.csv"
COLS = ["scene", "vm", "verdict", "held", "blocked_calls", "doability_l1_first_line", "cost_usd", "finished", "toolkit_suspect", "toolkit_snippet"]
from refresh import refresh, COLS as RCOLS
from tsuspect import fetch as md_fetch, suspect as md_suspect
VERDICTS = ["GOAL INVALID", "GOAL VALID", "CHECK DEFECT", "SCENE DEFECT", "NOT SHOWN", "UNSTABLE"]
ALL = [l.strip() for l in open(D / "all.txt") if l.strip()]
GRACE = 600  # s after assignment before "not running + no result" counts as an infra failure


def log(*a):
    with open(D / "feeder.log", "a") as f:
        f.write(time.strftime("%H:%M:%S ") + " ".join(map(str, a)) + "\n")


def ssh(vm, cmd, t=120):
    z = VMS[vm][0]
    try:
        r = subprocess.run(["timeout", str(t), "gcloud", "compute", "ssh", vm, "--project", P, "--zone", z, "--command", cmd],
                           capture_output=True, text=True, timeout=t + 10)
        return r.returncode, r.stdout
    except Exception as e:
        return 1, str(e)


def lines(p):
    return [l.rstrip("\n") for l in open(p)] if p.exists() else []


def staged():
    return {l.split()[1] for l in lines(D / "staged.log") if l.startswith("ok ")}


def bucket_result(sid):
    r = subprocess.run(["gcloud", "storage", "cat", f"{BUCKET}/{sid}/result.json"], capture_output=True, text=True)
    if r.returncode:
        return None
    try:
        return json.loads(r.stdout)
    except Exception:
        return None


def infra_fail(res):
    runs = res.get("agent_runs") or []
    if not runs: return True
    if res.get("verdict_line", "").startswith("(no "):  # no DOABILITY_L1.md written
        r = runs[-1]
        return bool(r.get("is_error")) and not r.get("timed_out")
    return False


def main():
    assigned = {}  # sid -> (vm, tag, t)
    for l in lines(D / "assigned.tsv"):
        s, vm, tag, t = l.split("\t"); assigned[s] = (vm, tag, float(t))
    retried = set(lines(D / "retried.txt")); done = set(lines(D / "done.txt"))
    ctr = int((D / "ctr.txt").read_text()) if (D / "ctr.txt").exists() else 0
    if not OUT.exists():
        csv.writer(open(OUT, "w", newline="")).writerow(COLS)
    while True:
        if (D / "STOP").exists():
            log("STOP file"); return
        running = {}
        for vm in VMS:
            rc, out = ssh(vm, 'pgrep -fa "[d]q.py .*--level level1" ; echo __END')
            if rc or "__END" not in out:
                log("ssh fail", vm, rc, out[-200:].replace("\n", " ")); running[vm] = None; continue
            running[vm] = [l for l in out.splitlines() if "--level level1" in l and "dqq.py" not in l and "pgrep" not in l]
        run_sids = {s for vm, ls in running.items() if ls for l in ls for s in [l.split("dq.py ", 1)[1].split()[0]]}
        # collect results / detect infra failures
        for s, (vm, tag, t) in list(assigned.items()):
            if s in done or s in run_sids or running.get(vm) is None:
                continue
            res = bucket_result(s)
            if res and not infra_fail(res):
                vl = res.get("verdict_line", "")
                v = next((x for x in VERDICTS if x in vl.upper()), "OTHER")
                blk = (res.get("tool_calls") or {}).get("blocked", "?")
                csv.writer(open(OUT, "a", newline="")).writerow(
                    [s, vm, v, res.get("held"), blk, vl, round(sum(r.get("cost_usd") or 0 for r in res.get("agent_runs") or []), 3),
                     res.get("finished"), *md_suspect(md_fetch(s)), "", ""])
                done.add(s); open(D / "done.txt", "a").write(s + "\n"); log("result", s, vm, v, "held" if res.get("held") else "")
            elif time.time() - t > GRACE:
                if s in retried:
                    csv.writer(open(OUT, "a", newline="")).writerow([s, vm, "INFRA FAIL", res.get("held") if res else "", "", (res or {}).get("verdict_line", "(no result.json)"), "", "", "", "", "", ""])
                    done.add(s); open(D / "done.txt", "a").write(s + "\n"); log("infra fail twice", s, vm)
                else:
                    retried.add(s); open(D / "retried.txt", "a").write(s + "\n"); del assigned[s]
                    log("requeue (infra)", s, vm, "result" if res else "no result")
                    # move the failed work dir aside on the VM so dqq does not skip it
                    ssh(vm, f'mkdir -p ~/rss/doab_level1_old && cd ~/rss/doab_level1 && [ -f {s}/result.json ] && mv {s} ../doab_level1_old/{s}.l1f_fail_$(date +%s); true')
        try:
            refresh(OUT, ssh)
        except Exception as e:
            log("refresh error", e)
        with open(D / "assigned.tsv", "w") as f:
            for s, (vm, tag, t) in assigned.items(): f.write(f"{s}\t{vm}\t{tag}\t{t}\n")
        # feed
        st = staged()
        queue = [s for s in ALL if s in st and s not in assigned and s not in done]
        for vm, (z, cap) in VMS.items():
            if running.get(vm) is None or not queue:
                continue
            n = cap - len(running[vm])
            if n <= 0:
                continue
            batch, queue = queue[:n], queue[n:]
            ctr += 1; (D / "ctr.txt").write_text(str(ctr))
            tag = f"{vm.split('-')[-1]}_{ctr:03d}"; port = 8000 + (ctr * 8) % 200
            cmd = (f"cd ~/rss && printf '%s\\n' {' '.join(batch)} > l1f_{tag}.txt && (setsid nohup ~/rss/robosimstudio/.venv/bin/python dqq.py "
                   f"l1f_{tag}.txt --keys ~/.claude-rss/k1.env,~/.claude-rss/k2.env --slots {len(batch)} --port-base {port} --minutes 30 "
                   f"--level level1 > dqq_l1f_{tag}.log 2>&1 < /dev/null &) ; echo LAUNCHED")
            rc, out = ssh(vm, cmd)
            if "LAUNCHED" in out:
                now = time.time()
                for s in batch:
                    assigned[s] = (vm, tag, now)
                    open(D / "assigned.tsv", "a").write(f"{s}\t{vm}\t{tag}\t{now}\n")
                log("launch", vm, tag, *batch)
            else:
                log("launch fail", vm, rc, out[-200:]); queue = batch + queue
        left = [s for s in ALL if s not in done]
        if not left or (not [s for s in left if s in assigned] and not [s for s in left if s in st] and "runner done" in (D / "staged.log").read_text()):
            log("all done"); return
        time.sleep(180)


if __name__ == "__main__":
    main()
