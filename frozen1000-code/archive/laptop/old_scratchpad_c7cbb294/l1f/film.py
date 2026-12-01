"""Film follow-up Level 1 (2026-11-13): fresh run on the film re-export bundle, no old-goal hint.
Per scene SID: wait for film_reexport/out/SID/ACCEPTED (written >= 02:30Z, no newer HOLD), and for prio.py to have
launched its whole list; stage to_gcp/doability/SID__film = staged twin (minus any doability/) + film isaac/ (bucket to
bucket); launch dq.py SID__film --level level1 on a VM with free Level 1 capacity in feeder2's sleep window; wait for
the result; under flock append the row to the flagged-389 CSV and mark the old SID row superseded."""
import csv, fcntl, json, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import feeder2 as F
from tsuspect import fetch as md_fetch, suspect as md_suspect
from prio import quiet_window

D = Path(__file__).resolve().parent
SIDS = ["egoinfinity__5c4a7756929b483c8b1c59e1b05bf7ad"]  # 0ead91 written separately (film_0ead91_row.py)
G = "gs://rss-frozen1000-sync"
OUT = F.DESK / "doability_l1_flagged389_results.csv"
NOTE = {"egoinfinity__0ead91b2452b423b95dbc2f85821c0ea": "6 clasp-in-zip_bag checks", "egoinfinity__5c4a7756929b483c8b1c59e1b05bf7ad": "bag containment checks"}


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def accepted(sid):
    r = subprocess.run(["gcloud", "storage", "ls", "-l", f"{G}/film_reexport/out/{sid}/ACCEPTED", f"{G}/film_reexport/out/{sid}/HOLD"],
                       capture_output=True, text=True).stdout
    t = {l.split()[-1].rsplit("/", 1)[1]: l.split()[1] for l in r.splitlines() if l.strip() and l.split()[-1].startswith("gs://")}
    a = t.get("ACCEPTED")
    return bool(a and a >= "2026-11-13T02:30:00Z" and (t.get("HOLD") is None or t["HOLD"] < a))


def prio_done_launching():
    log = (D / "prio.log").read_text()
    need = [l.strip() for l in open(D / "prio_sids.txt") if l.strip()]
    return all(s in log for s in need)


def stage(sid):
    dst = f"{G}/to_gcp/doability/{sid}__film"
    r1 = subprocess.run(["gcloud", "storage", "rsync", "-r", "-x", r"(^|.*/)doability(/.*)?$", f"{G}/to_gcp/doability/{sid}/twin", f"{dst}/twin"], capture_output=True, text=True)
    r2 = subprocess.run(["gcloud", "storage", "rsync", "-r", "-x", r"(^|.*/)__pycache__(/.*)?$", f"{G}/film_reexport/out/{sid}/isaac", f"{dst}/isaac"], capture_output=True, text=True)
    return r1.returncode == 0 and r2.returncode == 0


def main():
    todo = list(SIDS); where = {}; launched_at = {}; staged = set()
    while todo:
        time.sleep(60)
        if not prio_done_launching():
            continue
        ready = [s for s in todo if accepted(s)]
        for s in ready:
            if s not in staged:
                if stage(s): staged.add(s); say("staged", s + "__film")
                else: say("stage failed", s)
        ready = [s for s in ready if s in staged]
        if not ready:
            continue
        quiet_window()
        for vm, (z, cap) in F.VMS.items():
            if not ready:
                break
            rc, out = F.ssh(vm, 'pgrep -fa "[d]q.py .*--level level1|[e]l1job.py" ; echo __END')
            if rc or "__END" not in out:
                continue
            n = len([l for l in out.splitlines() if ("--level level1" in l or "el1job.py" in l) and "dqq.py" not in l and "pgrep" not in l and "python" in l])
            if cap - n <= 0:
                continue
            s = ready.pop(0); tag = f"{vm.split('-')[-1]}_film{int(time.time()) % 10000}"
            cmd = (f"cd ~/rss && printf '%s\\n' {s}__film > l1f_{tag}.txt && (setsid nohup ~/rss/robosimstudio/.venv/bin/python dqq.py "
                   f"l1f_{tag}.txt --keys ~/.claude-rss/k1.env,~/.claude-rss/k2.env --slots 1 --port-base 8295 --minutes 30 "
                   f"--level level1 > dqq_l1f_{tag}.log 2>&1 < /dev/null &) ; echo LAUNCHED")
            rc, o = F.ssh(vm, cmd)
            if "LAUNCHED" in o:
                todo.remove(s); where[s] = vm; launched_at[s] = time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime(time.time() - 60))
                say("launched", vm, tag, s + "__film")
    results = {}; t0 = time.time()
    while len(results) < len(SIDS) and time.time() - t0 < 4 * 3600:
        time.sleep(60)
        for s in SIDS:
            if s in results: continue
            r = F.bucket_result(s + "__film")
            if r and (r.get("started") or "") >= launched_at[s] and r.get("verdict_line"):
                results[s] = r; say("RESULT", s + "__film", where[s], r.get("verdict_line"), "held" if r.get("held") else "", "blocked", (r.get("tool_calls") or {}).get("blocked"))
    quiet_window()
    lk = open(OUT, "a"); fcntl.flock(lk, fcntl.LOCK_EX)
    rows = list(csv.reader(open(OUT)))
    for row in rows[1:]:
        if row and row[0] in results:
            while len(row) < len(F.BASE): row.append("")
            row[11] = (row[11] + "; " if row[11] else "") + f"SUPERSEDED by {row[0]}__film (film re-export run; old GOAL VALID was a false pass: film let items through)"
    for s, r in results.items():
        vl = r.get("verdict_line", "")
        rows.append([s + "__film", where[s], F.verdict_of(vl), r.get("held"), (r.get("tool_calls") or {}).get("blocked", "?"), vl,
                     round(sum((x.get("cost_usd") or 0) for x in r.get("agent_runs") or []), 3), r.get("finished"), *md_suspect(md_fetch(s + "__film")),
                     "", f"fresh run on film re-export bundle ({NOTE[s]}); supersedes the {s} row; NOT SHOWN is a plausible honest outcome for bag insertion"])
    tmp = OUT.with_suffix(".filmtmp")
    with open(tmp, "w", newline="") as f: csv.writer(f).writerows(rows)
    tmp.replace(OUT)
    fcntl.flock(lk, fcntl.LOCK_UN); lk.close()
    say("rows written", len(results))


if __name__ == "__main__":
    main()
