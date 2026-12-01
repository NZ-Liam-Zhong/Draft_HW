"""Laptop: keep machine E's Claude builders fed with eval rebuild clips taken from D's and C's WAITING sources
(user-approved 2026-11-06 ~23:05 UTC; budget ~$350 of Claude API cost for the eval rebuilds).

Every loop (default 180 s):
  1. E's state (ssh rss-e-u e_state.py): per runner queue (A = queue_claude_e.csv, GPUs 0,1; B = queue_claude_e2.csv,
     GPU 2) its slots, running and waiting jobs; every E result's cost (claude_usage.cost_usd) and pass.
  2. Cost -> scratchpad/e_cost.txt. spent = finished + running sessions' own result costs; projected = finished +
     running/waiting jobs at max(live, average finished cost).
  3. If spent > $330 (STOP_AT): no more claims; the clips claimed but not started on E are given back to their host
     (E job.json -> job.json.returned; host job.json.on_E -> job.json.hold) and BUDGET_STOP is written. Never claims
     while projected + one more job > $330.
  4. Each live runner queue is topped up to max(2, 2 x idle slots) waiting jobs. A clip is claimed on D or C
     (e_claim.sh: job.json.hold or unstarted job.json -> job.json.on_E, staged on the shared disk under
     hosts/<D|C>/e_xfer), then E takes it (e_take.sh: ~/rss/sources/<id>/, queue row). Clips are taken from the END
     of a host's own rebuild order (its later clips), from the host with more waiting clips per worker.
  5. Prune on E the twin, attempts and clip of every E result already delivered to the NAS by pull_e_main.py
     (results/<name> kept).
  Ends when every eval rebuild id has started somewhere.

    nohup setsid python3 -u feed_e.py [--every 180] [--once] >> feed_e.log 2>&1 &
Stop: touch scratchpad/feed_e/STOP (or kill the process). Runners on E keep running what they have.
"""
import json, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCR = HERE.parent
IDS = [l.strip() for l in open(SCR / "eval_rebuild_ids.txt") if l.strip()]
COST_TXT = SCR / "e_cost.txt"
NAS = Path("/mnt/nas/Finished_Scenes/rss")
E = "rss-e-u"
EPY = "/home/rss/rss/robosimstudio/.venv/bin/python"
HOSTS = {"rss-d-u": ("D", 6), "rss-c-u": ("C", 2)}  # host -> (shared-disk xfer label, Codex workers)
QFILE = {"A": "/home/rss/rss/runner/queue_claude_e.csv", "B": "/home/rss/rss/runner/queue_claude_e2.csv",
         "C": "/home/rss/rss/runner/queue_claude_e3.csv"}
# Runners: A = GPU 1 x 2 (the pilot runner, restarted once its jobs end), B = GPU 2 x 2, C = GPU 0 x 2.
QGPUS = {"A": "1", "B": "2", "C": "0"}  # the pilot runner (gpus 0,1 x 1) on queue A is NOT fed
QSLOTS = {"A": 2, "B": 2, "C": 2}  # a queue is fed only once its runner runs with this many slots (A: after the restart)
STOP_AT, HARD_CAP, DEFAULT_AVG = 330.0, 350.0, 2.5
PRUNED = HERE / "pruned.txt"
EXTRAS, EXTRAS_TAKEN = HERE / "extras.txt", HERE / "extras_taken.txt"  # failed rebuilds, after the eval clips


def log(m):
    print(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {m}", flush=True)


def ssh(host, cmd, inp=None, timeout=300):
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", host, cmd], input=inp, capture_output=True, text=True,
                       timeout=timeout)
    return r.stdout


def host_states():
    """host -> list of (id, state) in the host's own rebuild order (only the eval rebuild ids)."""
    out, ids = {}, set(IDS)
    for h in HOSTS:
        txt = ssh(h, "cat ~/rss/runner/evalrebuild_ids.txt | bash ~/rss/runner/evstate_e.sh")
        out[h] = [tuple(l.split()) for l in txt.splitlines() if len(l.split()) == 2 and l.split()[0] in ids]
    return out


def costs(st):
    res = st["results"]
    done = {n: r for n, r in res.items() if r["done"]}
    fin = sum(r["cost"] for r in done.values())
    avg = fin / len(done) if done else DEFAULT_AVG
    run = {n: r for n, r in res.items() if not r["done"]}
    spent = fin + sum(r["cost"] for r in run.values())
    waiting = sum(len(q["waiting"]) for q in st["queues"].values())
    projected = fin + sum(max(r["cost"], avg) for r in run.values()) + avg * waiting
    npass = sum(1 for r in done.values() if r["pass"])
    return dict(finished_cost=round(fin, 2), n_done=len(done), n_pass=npass, avg=round(avg, 2),
                running=len(run), waiting=waiting, spent=round(spent, 2), projected=round(projected, 2))


def write_cost(c, st, note=""):
    q = st["queues"]
    txt = (f"E Claude eval rebuilds, {time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}\n"
           f"spent_usd {c['spent']:.2f}   (finished {c['finished_cost']:.2f} + running sessions' reported cost)\n"
           f"projected_usd {c['projected']:.2f}   (running/waiting at max(live, avg))\n"
           f"finished {c['n_done']}  passed {c['n_pass']}  pass_rate "
           f"{(c['n_pass'] / c['n_done'] * 100 if c['n_done'] else 0):.0f}%  avg_cost_per_scene {c['avg']:.2f}\n"
           f"running {c['running']}  waiting_on_E {c['waiting']}  "
           + "  ".join(f"slots {k} {v['slots']} (pid {v['pid']})" for k, v in q.items()) + "\n"
           f"E disk free {st.get('disk_free_gb')} GB\n"
           f"stop feeding at spent > {STOP_AT}, hard cap {HARD_CAP}\n{note}")
    COST_TXT.write_text(txt)


def give_back(st):
    """Budget stop: the clips claimed for E but not started go back to their host's hold."""
    for k, q in st["queues"].items():
        for s in q["waiting"]:
            o = ssh(E, f"S=~/rss/sources/{s}; [ ! -d ~/rss/results/{s}__claude ] && mv -n $S/job.json $S/job.json.returned "
                       f"&& cat $S/origin_host").strip()
            if o in HOSTS:
                log(f"budget stop: gave back {s} to {o}: {ssh(o, f'bash ~/rss/runner/e_unclaim.sh {s}').strip()}")


def take_staged():
    """Sources staged on the shared disk but not taken by E yet (an earlier take failed)."""
    for h, (lab, _) in HOSTS.items():
        for s in ssh(E, f"ls /autodl-fs/data/rss/hosts/{lab}/e_xfer 2>/dev/null").split():
            if s.endswith(".tmp"):
                continue
            yield h, lab, s


def claim(n_need, st, hs, c):
    """Claim up to n_need clips (dict queue -> count). Returns list of (id, host, queue)."""
    got = []
    waiting = {h: [s for s, x in hs[h] if x in ("hold", "released")] for h in HOSTS}
    for qk, n in n_need.items():
        for _ in range(n):
            if c["projected"] + c["avg"] > STOP_AT:
                log(f"not claiming: projected {c['projected']:.2f} + avg {c['avg']:.2f} > {STOP_AT}")
                return got
            cand = [h for h in HOSTS if waiting[h]]
            if not cand:
                return got
            h = max(cand, key=lambda h: len(waiting[h]) / HOSTS[h][1])
            s = waiting[h].pop()  # the host's last waiting clip in its own order
            lab = HOSTS[h][0]
            r = ssh(h, f"bash ~/rss/runner/e_claim.sh {s} /autodl-fs/data/rss/hosts/{lab}/e_xfer").strip()
            if r != "claimed":
                log(f"{s} on {h}: {r}")
                continue
            t = ssh(E, f"bash ~/rss/runner/e_take.sh /autodl-fs/data/rss/hosts/{lab}/e_xfer {s} {QFILE[qk]} {h}").strip()
            log(f"claimed {s} from {h} -> E queue {qk}: {t}")
            if t == "taken":
                got.append((s, h, qk))
                c["projected"] += c["avg"]
    return got


def prune(st):
    done = set(PRUNED.read_text().split()) if PRUNED.exists() else set()
    for n, r in st["results"].items():
        if not r["done"] or n in done:
            continue
        sid = n.rpartition("__")[0]
        delivered = False
        for d in (NAS / sid, NAS / sid / "_claude"):
            try:
                if (d / "status.json").exists() and (d / "status.host").read_text().strip() == E:
                    sj = json.loads((d / "status.json").read_text())
                    delivered = sj.get("name") == n
            except (OSError, ValueError):
                pass
            if delivered:
                break
        if not delivered:
            continue
        o = ssh(E, f"cd ~/rss && rm -rf robosimstudio/examples/live/twins/{n} attempts/{n} sources/{sid}/clip.mp4 && echo ok")
        if o.strip() == "ok":
            done.add(n)
            PRUNED.write_text("\n".join(sorted(done)) + "\n")
            log(f"pruned E twin/attempts/clip of delivered {n}")


def main():
    every = float(sys.argv[sys.argv.index("--every") + 1]) if "--every" in sys.argv else 180
    once = "--once" in sys.argv
    stopped = (HERE / "BUDGET_STOP").exists()
    while True:
        if (HERE / "STOP").exists():
            log("STOP file: exiting"); return
        try:
            st = json.loads(ssh(E, f"{EPY} ~/rss/runner/e_state.py 2>/dev/null"))
            c = costs(st)
            note = ""
            if c["spent"] > STOP_AT and not stopped:
                stopped = True
                (HERE / "BUDGET_STOP").write_text(f"{time.ctime()} spent {c['spent']:.2f} > {STOP_AT}\n")
                log(f"BUDGET STOP: spent {c['spent']:.2f} > {STOP_AT}; no more claims, giving back waiting clips")
                give_back(st)
            if stopped:
                note = "BUDGET STOP: not feeding E; running jobs finish. Report to the operator.\n"
            write_cost(c, st, note)
            for h, lab, s in take_staged():
                if not stopped:
                    t = ssh(E, f"bash ~/rss/runner/e_take.sh /autodl-fs/data/rss/hosts/{lab}/e_xfer {s} {QFILE['B']} {h}").strip()
                    log(f"took staged {s} from {h}: {t}")
            hs = host_states()
            e_started = {n.rpartition("__")[0] for n in st["results"]}
            started = {s for h in hs for s, x in hs[h] if x == "started"} | e_started
            left = [s for s in IDS if s not in started]
            extras = [l.split() for l in EXTRAS.read_text().splitlines() if l.strip() and not l.startswith("#")] \
                if EXTRAS.exists() else []
            taken_x = set(EXTRAS_TAKEN.read_text().split()) if EXTRAS_TAKEN.exists() else set()
            extras = [x for x in extras if x[0] not in taken_x]
            if not left and not extras:
                log("every eval rebuild clip has started somewhere (and the extras are queued); feed_e done")
                prune(st); return
            on_e = {s for h in hs for s, x in hs[h] if x in ("on_E", "blocked_on_E")}
            unclaimed = [s for s in left if s not in on_e]
            if not stopped:
                # Azure content-filter blocked clips (job.json.blocked on D/C) go to E first, whatever the target
                # (coordinator 2026-11-06); their markers on D/C stay, sent_to_E records the hand-over.
                live = [k for k, q in st["queues"].items() if q["pid"] and q["slots"] == QSLOTS[k] and q.get("gpus") == QGPUS[k]]
                for h in HOSTS:
                    for s in [s for s, x in hs[h] if x == "blocked"]:
                        if not live or c["projected"] + c["avg"] > STOP_AT:
                            break
                        qk = min(live, key=lambda k: (len(st["queues"][k]["waiting"]) + len(st["queues"][k]["running"]))
                                 / st["queues"][k]["slots"])
                        lab = HOSTS[h][0]
                        r = ssh(h, f"bash ~/rss/runner/e_claim_blocked.sh {s} /autodl-fs/data/rss/hosts/{lab}/e_xfer").strip()
                        if r != "claimed":
                            log(f"blocked {s} on {h}: {r}"); continue
                        t = ssh(E, f"bash ~/rss/runner/e_take.sh /autodl-fs/data/rss/hosts/{lab}/e_xfer {s} {QFILE[qk]} {h}").strip()
                        log(f"content-blocked {s} from {h} -> E queue {qk}: {t}")
                        if t == "taken":
                            st["queues"][qk]["waiting"].append(s); c["projected"] += c["avg"]
                need = {}
                for qk, q in st["queues"].items():
                    if not q["pid"] or q["slots"] != QSLOTS[qk] or q.get("gpus") != QGPUS[qk]:
                        continue
                    idle = max(0, q["slots"] - len(q["running"]))
                    n = max(2, 2 * idle) - len(q["waiting"])
                    if n > 0:
                        need[qk] = n
                if need and unclaimed:
                    got = claim(need, st, hs, c)
                    if got:
                        log(f"claimed {len(got)} this round")
                elif need and extras:
                    # Every eval clip is started or on E: now the approved failed rebuilds (extras.txt), at the end.
                    for qk, n in need.items():
                        while n > 0 and extras and c["projected"] + c["avg"] <= STOP_AT:
                            sid, h, cat = extras.pop(0)[:3]
                            lab = HOSTS[h][0]
                            r = ssh(h, f"bash ~/rss/runner/e_copy_extra.sh {sid} /autodl-fs/data/rss/hosts/{lab}/e_xfer").strip()
                            if r != "claimed":
                                log(f"extra {sid} on {h}: {r}"); continue
                            note = (f"\n\n## Earlier Codex rebuild on C (failed)\nC's Codex build and repair were delivered failing "
                                    f"(KNOWN_FAILING on the NAS). Their results are in C's results/{sid}__codex/status.json; "
                                    f"failure category: {cat}. Avoid repeating that failure.\n")
                            ssh(f"{h}", f"cat >> /autodl-fs/data/rss/hosts/{lab}/e_xfer/{sid}/previous_attempts.md", inp=note)
                            tk = ssh(E, f"bash ~/rss/runner/e_take.sh /autodl-fs/data/rss/hosts/{lab}/e_xfer {sid} {QFILE[qk]} {h}").strip()
                            log(f"extra (failed rebuild) {sid} from {h} -> E queue {qk}: {tk}")
                            if tk == "taken":
                                taken_x.add(sid); EXTRAS_TAKEN.write_text("\n".join(sorted(taken_x)) + "\n")
                                n -= 1; c["projected"] += c["avg"]
            nwait = {h: sum(1 for s, x in hs[h] if x in ("hold", "released")) for h in hs}
            log(f"spent ${c['spent']:.2f} proj ${c['projected']:.2f} done {c['n_done']} pass {c['n_pass']} "
                f"running {c['running']} waitingE {c['waiting']} | left unstarted {len(left)} "
                f"(waiting D {nwait['rss-d-u']} C {nwait['rss-c-u']})")
            prune(st)
        except Exception as exc:  # noqa: BLE001
            log(f"loop error {type(exc).__name__}: {exc}")
        if once:
            return
        time.sleep(every)


if __name__ == "__main__":
    main()
