"""L1 RE-SCORE SERVICE (VM side, runs on rss-fix-l4d, one long-lived nohup process). 2026-11-13.
Re-runs the full Level 1 agent on the released version of every scene the laptop shim (l1rs/shim.py) stages.
Logic copied from scratchpad/l1f/feeder3.py (launch prep, result rules, infra retry, GOAL INVALID-first parsing), run
locally on this VM. VM-to-VM ssh is not possible (no keys, compute scope missing), so launches go to THIS VM only.
Files (~/rss/l1rs/):
  inbox.tsv   appended by the shim after a scene is staged to to_gcp/doability/SID:
              seq sid fid rel_utc fix_type kind scene_md5 old_verdict reason
  outbox.jsonl results/events, read by the shim (it writes the Desktop CSVs): {"n":..,"t":"result"|"carried"|"deploy"|"skip",..}
  state.json  jobs; svc.log; STOP (exit)
Rules: results count only if Isaac completed (a level1_result.json written after launch); an infra fail (or no Isaac)
gets one retry (60 min budget), then an INFRA FAIL row. Never launch a scene another process on this VM is using.
A release that carries a fresh L1 (VERIFY.json scene_usda_md5 == released scene md5 with L1_after) is not re-run."""
import json, os, subprocess, time
from datetime import datetime
from pathlib import Path

H = Path.home() / "rss" / "l1rs"
BUCKET = "gs://rss-frozen1000-sync/from_gcp/doability_level1"
STAGED = "gs://rss-frozen1000-sync/to_gcp/doability"
LEDGER = "gs://rss-frozen1000-sync/deploy/ledger/"
CAP_L1, CAP_ALL = 5, 8  # l1x caps for rss-fix-l4d (feeder2/3)
GRACE = 600
POLL = 300
VERDICTS = ["GOAL INVALID", "GOAL VALID", "CHECK DEFECT", "SCENE DEFECT", "NOT SHOWN", "UNSTABLE", "NOT APPLICABLE"]
VM = "rss-fix-l4d"


def log(*a):
    with open(H / "svc.log", "a") as f:
        f.write(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + " ".join(map(str, a)) + "\n")


def sh(cmd, t=120, inp=None):
    try:
        r = subprocess.run(["bash", "-c", cmd] if isinstance(cmd, str) else cmd, input=inp, capture_output=True, text=True, timeout=t)
        return r.returncode, r.stdout
    except Exception as e:
        return 1, str(e)


def ts(s):
    for f in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            d = datetime.strptime(s, f)
            return d.timestamp() if d.tzinfo else d.timestamp() - time.timezone
        except Exception:
            pass
    return None


def utc(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def verdict_of(vl):
    u = vl.upper()  # GOAL INVALID first (it contains GOAL VALID's words)
    return next((x for x in VERDICTS if u.startswith(x)), None) or next((x for x in VERDICTS if x in u), "OTHER")


def infra_fail(res):
    runs = res.get("agent_runs") or []
    if not runs: return True
    if res.get("verdict_line", "").startswith("(no "):
        return bool(runs[-1].get("is_error")) and not runs[-1].get("timed_out")
    return False


def bucket_json(p):
    rc, out = sh(["gcloud", "storage", "cat", p], 60)
    try:
        return json.loads(out) if rc == 0 else None
    except Exception:
        return None


def isaac_ran(sid, t):
    rc, out = sh(["gcloud", "storage", "ls", "-l", f"{BUCKET}/{sid}/doability/**level1_result.json"], 90)
    st = utc(t - 120)
    return any(len(l.split()) == 3 and l.split()[1] >= st for l in out.splitlines())


import re
PATS = [r"doab_eval",
        r"toolkit[^.\n]{0,160}\b(ignor\w*|cannot|can't|can ?not|does not|doesn't|unable|not support\w*|unsupported|bug\w*|drops?|disregard\w*)",
        r"\b(ignor\w*|disregard\w*|not support\w*|unsupported)\b[^.\n]{0,80}\b(argument|arg|landmark|point_a|point_b|parameter|field)s?\b",
        r"\b(cannot|can't|can ?not) (be )?measured?\b[^.\n]{0,80}\b(as written|toolkit|evaluator)"]
RX = re.compile("|".join(f"(?:{p})" for p in PATS), re.I)


def suspect(sid):  # = l1f/tsuspect.py
    rc, text = sh(["gcloud", "storage", "cat", f"{BUCKET}/{sid}/doability/DOABILITY_L1.md"], 90)
    m = RX.search(text) if rc == 0 else None
    if not m: return 0, ""
    s = max(text.rfind(". ", 0, m.start()), text.rfind("\n\n", 0, m.start())) + 1; e = text.find(". ", m.end())
    return 1, " ".join(text[s:e if e > 0 else m.end() + 100].split())[:220]


class S:
    def __init__(s):
        p = H / "state.json"
        d = json.loads(p.read_text()) if p.exists() else {}
        s.inbox_n = d.get("inbox_n", 0)       # inbox lines consumed
        s.want = d.get("want", {})            # sid -> latest inbox entry (dict) not yet run
        s.run = d.get("run", {})              # sid -> {entry, t, tag, retry, minutes}
        s.retried = d.get("retried", {})      # sid -> seq that already used its retry
        s.ledger = set(d.get("ledger", []))
        s.ctr = d.get("ctr", 0); s.out_n = d.get("out_n", 0)
        s.first = not p.exists()

    def save(s):
        tmp = H / "state.json.tmp"
        tmp.write_text(json.dumps(dict(inbox_n=s.inbox_n, want=s.want, run=s.run, retried=s.retried, ledger=sorted(s.ledger),
                                       ctr=s.ctr, out_n=s.out_n)))
        os.replace(tmp, H / "state.json")

    def emit(s, **k):
        s.out_n += 1; k["n"] = s.out_n; k["utc"] = utc(time.time())
        with open(H / "outbox.jsonl", "a") as f: f.write(json.dumps(k) + "\n")


FIELDS = ["seq", "sid", "fid", "rel_utc", "fix_type", "kind", "scene_md5", "old_verdict", "reason"]


def read_inbox(st):
    p = H / "inbox.tsv"
    if not p.exists(): return
    ls = p.read_text().splitlines()
    for l in ls[st.inbox_n:]:
        f = l.split("\t")
        if len(f) != len(FIELDS): log("bad inbox line", l[:200]); continue
        e = dict(zip(FIELDS, f)); e["seq"] = int(e["seq"])
        sid = e["sid"]
        if sid in st.want and st.want[sid]["seq"] > e["seq"]: continue
        if sid in st.run and st.run[sid]["entry"]["seq"] >= e["seq"]: continue
        # fresh L1 carried by the release itself?
        v = bucket_json(f"{STAGED}/{sid}/VERIFY.json") if e["kind"] == "rss" else None
        la = (v or {}).get("L1_after") or {}
        if v and e["scene_md5"] and v.get("scene_usda_md5") == e["scene_md5"] and isinstance(la.get("pass"), bool):
            st.emit(t="carried", sid=sid, fid=e["fid"], seq=e["seq"], pass_=la["pass"], checks=la.get("checks", ""), fix_type=e["fix_type"])
            log("carried (VERIFY md5 match)", sid, la["pass"]); st.want.pop(sid, None); continue
        st.want[sid] = e
        log("queued", e["seq"], sid, e["kind"], e["fix_type"], "(re-run after the running one)" if sid in st.run else "")
    st.inbox_n = len(ls)


def running():
    rc, out = sh('pgrep -fa "[d]q.py |[e]l1job.py" ; echo __END', 30)
    if "__END" not in out: return None, None, None
    ls = [l for l in out.splitlines() if "python" in l and "dqq.py" not in l and "pgrep" not in l]
    l1 = [l for l in ls if "--level level1" in l or "el1job.py" in l]
    sids = set()
    for l in l1:
        k = "dq.py " if "dq.py " in l else "el1job.py "
        if k in l: sids.add(l.split(k, 1)[1].split()[0])
    return len(l1), len(ls), sids


def collect(st, run_sids):
    for sid, j in list(st.run.items()):
        if sid in run_sids: continue
        e, t = j["entry"], j["t"]
        res = bucket_json(f"{BUCKET}/{sid}/result.json")
        if res and (ts(res.get("started", "")) or 0) < t - 120: res = None  # an older run's result.json
        no_isaac = bool(res) and not infra_fail(res) and not isaac_ran(sid, t)
        if res and not infra_fail(res) and not no_isaac:
            vl = res.get("verdict_line", "")
            scripted = any(r.get("scripted") for r in res.get("agent_runs") or [])
            sus = (0, "") if scripted else suspect(sid)
            row = [sid, VM, verdict_of(vl), res.get("held"), (res.get("tool_calls") or {}).get("blocked", "?"), vl,
                   round(sum((r.get("cost_usd") or 0) for r in res.get("agent_runs") or []), 3), res.get("finished"),
                   sus[0], sus[1], "", "", res.get("unmodelled_mechanisms", ""), res.get("n_numeric_checks", ""),
                   e["fid"], e["kind"], utc(t), e["old_verdict"], e["reason"]]
            st.emit(t="result", sid=sid, fid=e["fid"], seq=e["seq"], row=row)
            log("result", sid, verdict_of(vl), "retry" if j.get("retry") else ""); del st.run[sid]
        elif time.time() - t > GRACE:
            why = "no Isaac level1_result from this run" if no_isaac else ("infra: " + (res or {}).get("verdict_line", "no new result.json"))[:200]
            if st.retried.get(sid) == e["seq"]:
                row = [sid, VM, "INFRA FAIL", (res or {}).get("held", ""), "", why, "", "", "", "", "", "", "", "",
                       e["fid"], e["kind"], utc(t), e["old_verdict"], e["reason"]]
                st.emit(t="result", sid=sid, fid=e["fid"], seq=e["seq"], row=row)
                log("infra fail twice", sid, why); del st.run[sid]
            else:
                st.retried[sid] = e["seq"]; del st.run[sid]
                if sid not in st.want: st.want[sid] = dict(e, _retry=1)
                log("requeue (infra, 1 retry)", sid, why)


def launch(st, sids, kind, minutes):
    st.ctr += 1; tag = f"rs_{st.ctr:03d}"
    live = "~/rss/robosimstudio/examples/live/twins"
    sc = ["set -u", f"A=~/rss/l1x_prerun/{tag}_$(date +%s)", "OK=''"]
    for s in sids:
        sc.append(f"if pgrep -f '{s}' >/dev/null; then echo BUSY {s}; else mkdir -p $A/{s}; "
                  f"for d in ~/rss/doab_level1/{s} {live}/{s}__level1 {live}/{s}__isaac ~/rss/l1eval/work/{s}; do "
                  f"[ -e $d ] && mv $d $A/{s}/; done; OK=\"$OK {s}\"; fi")
    if kind == "rss":
        sc.append(f"[ -n \"$OK\" ] && cd ~/rss && printf '%s\\n' $OK > l1rs_{tag}.txt && (setsid nohup ~/rss/robosimstudio/.venv/bin/python dqq.py "
                  f"l1rs_{tag}.txt --keys ~/.claude-rss/k1.env,~/.claude-rss/k2.env --slots $(echo $OK | wc -w) --port-base {8400 + (st.ctr % 20) * 8} "
                  f"--minutes {minutes} --level level1 > dqq_l1rs_{tag}.log 2>&1 < /dev/null &)")
    else:
        sc.append("mkdir -p ~/rss/l1eval; i=0; for s in $OK; do k=k$(( (i % 2) + 1 )); "
                  f"(setsid nohup ~/rss/robosimstudio/.venv/bin/python ~/rss/l1eval/tools/pt_el1job.py $s --key ~/.claude-rss/$k.env "
                  f"--level level1 --package-task > ~/rss/l1eval/el1_l1rs_{tag}_$i.log 2>&1 < /dev/null &); i=$((i+1)); done")
    sc.append("echo LAUNCHED $OK")
    rc, out = sh("bash -s", 180, inp="\n".join(sc) + "\n")  # script on stdin: pgrep -f SID never matches this shell
    busy = [l.split()[1] for l in out.splitlines() if l.startswith("BUSY ")]
    la = [l for l in out.splitlines() if l.startswith("LAUNCHED")]
    return (la[0].split()[1:] if la else None), busy, tag, out


def feed(st, n1, nall, run_sids):
    free = min(CAP_L1 - n1, CAP_ALL - nall)
    if free <= 0 or not st.want: return
    for kind in ("rss", "eval"):
        for minutes in (30, 60):  # retries get 60 min (Isaac squeeze)
            cand = [s for s, e in sorted(st.want.items(), key=lambda x: ("TARGETED" not in x[1]["fix_type"], x[1]["seq"]))
                    if e["kind"] == kind and (60 if e.get("_retry") else 30) == minutes and s not in st.run and s not in run_sids]
            cand = cand[:free]
            if not cand: continue
            la, busy, tag, out = launch(st, cand, kind, minutes)
            for s in busy: log("busy on vm (not launched, retry next poll)", s)
            if la is None:
                log("launch fail", out[-200:].replace("\n", " ")); continue
            now = time.time()
            for s in la:
                e = st.want.pop(s); st.run[s] = dict(entry=e, t=now, tag=tag, retry=bool(e.get("_retry")))
            if la: log("launch", tag, kind, minutes, *la)
            free -= len(la)
            if free <= 0: return


def ledger(st):
    rc, out = sh(["gcloud", "storage", "ls", LEDGER], 90)
    if rc: log("ledger ls failed"); return
    new = [l.strip() for l in out.splitlines() if l.strip().endswith(".json") and l.strip() not in st.ledger]
    for u in new:
        st.ledger.add(u)
        if st.first: continue  # baseline: existing entries are history
        d = bucket_json(u) or {}
        f = d.get("file", u.rsplit("/", 1)[-1])
        cls = ("evaluator" if any(k in f for k in ("doab_eval", "level1.py", "measure_start", "twin_info")) else
               "library_exporter" if f.startswith("robosimstudio/") or "export" in f else "other")
        st.emit(t="deploy", file=f, owner=d.get("owner", ""), cls=cls, done=d.get("done", []), dutc=d.get("utc", ""))
        log("deploy", cls, f, d.get("owner", ""))


def main():
    H.mkdir(parents=True, exist_ok=True)
    st = S(); log("start", "pid", os.getpid())
    while True:
        if (H / "STOP").exists():
            log("STOP file"); st.save(); return
        try:
            read_inbox(st)
            n1, nall, run_sids = running()
            if n1 is None:
                log("pgrep failed")
            else:
                collect(st, run_sids)
                feed(st, n1, nall, run_sids)
            ledger(st); st.first = False
            st.save()
            (H / "heartbeat").write_text(utc(time.time()) + f" want={len(st.want)} run={len(st.run)}\n")
        except Exception as ex:
            import traceback; log("loop error", repr(ex), traceback.format_exc()[-600:].replace("\n", " | "))
        time.sleep(POLL)


if __name__ == "__main__":
    main()
