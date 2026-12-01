"""Level 1 feeder for several batches at once (2026-11-12), one VM survey per cycle so the caps hold across batches.
Batches (each with its own state dir: all.txt, staged.log, assigned.tsv, done.txt, retried.txt):
  l1f  flagged 389 (rss, dq.py)  -> ~/Desktop/doability_l1_flagged389_results.csv
  l1r  rest RSS 319 (rss, dq.py) -> ~/Desktop/doability_l1_rest_results.csv
  l1e  rest eval 135 (el1job.py in ~/rss/l1eval) -> same rest CSV
Caps count every running Level 1 session on the VM (dq.py --level level1 and el1job.py), whoever started it."""
import csv, json, subprocess, time
from pathlib import Path
from tsuspect import fetch as md_fetch, suspect as md_suspect
from refresh import refresh

SP = Path(__file__).resolve().parent.parent
P = "domino-514406"
VMS = {"rss-fix-l4": ("asia-southeast1-a", 2), "rss-fix-l4b": ("asia-southeast1-a", 2),
       "rss-fix-l4d": ("asia-southeast1-c", 5), "rss-fix-l4e": ("asia-southeast1-c", 5), "rss-fix-l4f": ("asia-southeast1-c", 5)}  # 2026-11-13 raised (user-approved)
SLOTS = {"rss-fix-l4": 4, "rss-fix-l4b": 4, "rss-fix-l4d": 8, "rss-fix-l4e": 8, "rss-fix-l4f": 8}  # Isaac slots: all dq.py/el1job sessions <= this
EVAL_VMS = {"rss-fix-l4d", "rss-fix-l4e", "rss-fix-l4f"}
BUCKET = "gs://rss-frozen1000-sync/from_gcp/doability_level1"
DESK = Path.home() / "Desktop"
BASE = ["scene", "vm", "verdict", "held", "blocked_calls", "doability_l1_first_line", "cost_usd", "finished",
        "toolkit_suspect", "toolkit_snippet", "corrected_verdict", "held_note"]
REST = BASE + ["unmodelled_mechanisms", "n_numeric_checks"]
BATCHES = [dict(name="l1f", dir=SP / "l1f", kind="rss", out=DESK / "doability_l1_flagged389_results.csv", cols=BASE),
           dict(name="l1r", dir=SP / "l1r", kind="rss", out=DESK / "doability_l1_rest_results.csv", cols=REST),
           dict(name="l1e", dir=SP / "l1e", kind="eval", out=DESK / "doability_l1_rest_results.csv", cols=REST)]
VERDICTS = ["GOAL INVALID", "GOAL VALID", "CHECK DEFECT", "SCENE DEFECT", "NOT SHOWN", "UNSTABLE", "NOT APPLICABLE"]
GRACE = 600
LOG = SP / "l1f" / "feeder2.log"


def log(*a):
    with open(LOG, "a") as f:
        f.write(time.strftime("%H:%M:%S ") + " ".join(map(str, a)) + "\n")


def ssh(vm, cmd, t=120):
    try:
        r = subprocess.run(["timeout", str(t), "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", f"{vm}.{VMS[vm][0]}.{P}", cmd],
                           capture_output=True, text=True, timeout=t + 10)
        return r.returncode, r.stdout
    except Exception as e:
        return 1, str(e)


def lines(p):
    return [l.rstrip("\n") for l in open(p)] if p.exists() else []


def bucket_result(sid):
    r = subprocess.run(["timeout", "60", "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", f"rss-fix-l4d.asia-southeast1-c.{P}", f"gcloud storage cat {BUCKET}/{sid}/result.json"], capture_output=True, text=True)
    try:
        return json.loads(r.stdout) if r.returncode == 0 else None
    except Exception:
        return None


def infra_fail(res):
    runs = res.get("agent_runs") or []
    if not runs: return True
    if res.get("verdict_line", "").startswith("(no "):
        return bool(runs[-1].get("is_error")) and not runs[-1].get("timed_out")
    return False


def verdict_of(vl):
    u = vl.upper()
    return next((x for x in VERDICTS if u.startswith(x)), None) or next((x for x in VERDICTS if x in u), "OTHER")


def write_row(b, row):
    out = b["out"]
    if not out.exists():
        with open(out, "w", newline="") as f: csv.writer(f).writerow(b["cols"])
    with open(out, "a", newline="") as f: csv.writer(f).writerow(row + [""] * (len(b["cols"]) - len(row)))


def main():
    for b in BATCHES:
        d = b["dir"]; b["all"] = [l.strip() for l in open(d / "all.txt") if l.strip()]
        b["assigned"] = {}
        for l in lines(d / "assigned.tsv"):
            s, vm, tag, t = l.split("\t"); b["assigned"][s] = (vm, tag, float(t))
        b["retried"] = set(lines(d / "retried.txt")); b["done"] = set(lines(d / "done.txt"))
    ctr_p = SP / "l1f" / "ctr.txt"; ctr = int(ctr_p.read_text()) if ctr_p.exists() else 0
    while True:
        if (SP / "l1f" / "STOP").exists():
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
        for b in BATCHES:
            d = b["dir"]
            for s, (vm, tag, t) in list(b["assigned"].items()):
                if s in b["done"] or s in run_sids or running.get(vm) is None:
                    continue
                res = bucket_result(s)
                if res and not infra_fail(res):
                    vl = res.get("verdict_line", "")
                    blk = (res.get("tool_calls") or {}).get("blocked", "?")
                    sus = md_suspect(md_fetch(s))
                    write_row(b, [s, vm, verdict_of(vl), res.get("held"), blk, vl,
                                  round(sum((r.get("cost_usd") or 0) for r in res.get("agent_runs") or []), 3), res.get("finished"),
                                  *sus, "", "", res.get("unmodelled_mechanisms", ""), res.get("n_numeric_checks", "")])
                    b["done"].add(s); open(d / "done.txt", "a").write(s + "\n"); log(b["name"], "result", s, vm, verdict_of(vl), "HELD" if res.get("held") else "")
                elif time.time() - t > GRACE:
                    if s in b["retried"]:
                        write_row(b, [s, vm, "INFRA FAIL", (res or {}).get("held", ""), "", (res or {}).get("verdict_line", "(no result.json)")])
                        b["done"].add(s); open(d / "done.txt", "a").write(s + "\n"); log(b["name"], "infra fail twice", s, vm)
                    else:
                        b["retried"].add(s); open(d / "retried.txt", "a").write(s + "\n"); del b["assigned"][s]
                        log(b["name"], "requeue (infra)", s, vm, "result" if res else "no result")
                        wd = "~/rss/doab_level1" if b["kind"] == "rss" else "~/rss/l1eval/work"
                        ssh(vm, f'mkdir -p {wd}_failed && cd {wd} && [ -f {s}/result.json ] && mv {s} {wd}_failed/{s}.l1f_fail_$(date +%s); true')
            with open(d / "assigned.tsv", "w") as f:
                for s, (vm, tag, t) in b["assigned"].items(): f.write(f"{s}\t{vm}\t{tag}\t{t}\n")
        for out in {str(b["out"]): b for b in BATCHES}.values():
            try:
                refresh(out["out"], ssh, out["cols"])
            except Exception as e:
                log("refresh error", out["out"].name, repr(e))
        # feed: batches in order; each VM gets (cap - running) new sessions
        free = {vm: min(VMS[vm][1] - len(running[vm]), SLOTS[vm] - alln.get(vm, 0)) if running.get(vm) is not None else 0 for vm in VMS}
        for b in BATCHES:
            st = {l.split()[1] for l in lines(b["dir"] / "staged.log") if l.startswith("ok ")}
            queue = [s for s in b["all"] if s in st and s not in b["assigned"] and s not in b["done"]]
            for vm in VMS:
                if not queue or free[vm] <= 0 or (b["kind"] == "eval" and vm not in EVAL_VMS):
                    continue
                batch, queue = queue[:free[vm]], queue[free[vm]:]
                ctr += 1; ctr_p.write_text(str(ctr)); tag = f"{vm.split('-')[-1]}_{ctr:03d}"
                if b["kind"] == "rss":
                    port = 8000 + (ctr * 8) % 200
                    cmd = (f"cd ~/rss && printf '%s\\n' {' '.join(batch)} > l1f_{tag}.txt && (setsid nohup ~/rss/robosimstudio/.venv/bin/python dqq.py "
                           f"l1f_{tag}.txt --keys ~/.claude-rss/k1.env,~/.claude-rss/k2.env --slots {len(batch)} --port-base {port} --minutes 30 "
                           f"--level level1 > dqq_l1f_{tag}.log 2>&1 < /dev/null &) ; echo LAUNCHED")
                else:
                    parts = []
                    for i, s in enumerate(batch):
                        k = "k1" if (ctr + i) % 2 else "k2"
                        parts.append(f"(setsid nohup ~/rss/robosimstudio/.venv/bin/python ~/rss/l1eval/tools/el1job.py {s} --key ~/.claude-rss/{k}.env "
                                     f"--level level1 > ~/rss/l1eval/el1_{tag}_{i}.log 2>&1 < /dev/null &)")
                    cmd = "mkdir -p ~/rss/l1eval && " + " ; ".join(parts) + " ; echo LAUNCHED"
                rc, out = ssh(vm, cmd)
                if "LAUNCHED" in out:
                    now = time.time(); free[vm] -= len(batch)
                    for s in batch:
                        b["assigned"][s] = (vm, tag, now); open(b["dir"] / "assigned.tsv", "a").write(f"{s}\t{vm}\t{tag}\t{now}\n")
                    log(b["name"], "launch", vm, tag, *batch)
                else:
                    log(b["name"], "launch fail", vm, rc, out[-200:]); queue = batch + queue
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
