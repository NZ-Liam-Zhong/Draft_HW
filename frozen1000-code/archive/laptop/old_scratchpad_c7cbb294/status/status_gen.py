"""Status data for the RSS Batch Status page (2026-11-06). Writes summary.json, lanes.json, handfix.json, d_hourly.json
into this folder. NAS reads are cached by isaac_check.json mtime so a refresh takes seconds after the first run."""
import json, os, subprocess, time, re, datetime as dt
from pathlib import Path

OUT = Path(__file__).resolve().parent
S = OUT.parent
NAS = Path("/mnt/nas/Finished_Scenes/rss")
NOW = time.time()
iso = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat(timespec="seconds")


def sh(host, cmd, timeout=60):
    try:
        r = subprocess.run(["ssh", "-n", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15", host, cmd],
                           capture_output=True, text=True, timeout=timeout)
        return "\n".join(l for l in r.stdout.splitlines() if "setlocale" not in l)
    except Exception:
        return ""


def J(p):
    try:
        return json.load(open(p))
    except Exception:
        return None


# --- NAS: scenes delivered and usable (passes Isaac under today's rules) ---
cache_p = OUT / "nas_cache.json"
cache = J(cache_p) or {}
scenes = [s for s in os.listdir(NAS) if not s.startswith(("_", ".")) and (NAS / s).is_dir()]
# scenes failing the soft-motion rule (added 2026-11-06) count as usable only once re-checked under it
soft_fail = {l.split()[0] for l in open(S / "softmotion_fail.txt") if l.strip()}
usable = 0; handfix_total = 0
for s in scenes:
    handfix_total += (NAS / s / "HANDFIX.md").exists()
    ic = NAS / s / "isaac" / "isaac_check.json"
    try:
        m = ic.stat().st_mtime
    except OSError:
        cache[s] = {"m": 0, "ok": False}
        continue
    if cache.get(s, {}).get("m") != m or cache.get(s, {}).get("partial"):
        c = J(ic)
        # a report read mid-copy is unreadable: count it not-usable for now but re-read it next time (2026-11-06 fix:
        # a cached failed read had kept passing C scenes "not usable")
        cache[s] = {"m": m, "ok": bool(c and c.get("ok")) and (s not in soft_fail or "deform_motion_tol_m" in c),
                    "partial": c is None}
    # 2026-11-09: a KNOWN_FAILING.md (today's export fails although the old isaac_check.json says pass) is not usable
    usable += cache[s]["ok"] and not (NAS / s / "KNOWN_FAILING.md").exists()
json.dump(cache, open(cache_p, "w"))

# --- D: results and deliveries per hour (status.json mtime), workers running ---
d_out = sh("rss-d-u", "cd /autodl-fs/data/rss/hosts/D/results && for d in *; do stat -c %Y $d/status.json 2>/dev/null; done; "
                      "echo NRES $(ls | wc -l); echo WORKERS $(pgrep -f '[s]erve --port 810[0-9] ' | wc -l); echo LOAD $(cut -d' ' -f1 /proc/loadavg)")
d_results = int((re.search(r"NRES (\d+)", d_out) or [0, 0])[1])
d_times = [int(x) for x in d_out.split() if x.isdigit() and len(x) == 10]
d_workers = int((re.search(r"WORKERS (\d+)", d_out) or [0, 0])[1])
d_load = float((re.search(r"LOAD ([\d.]+)", d_out) or [0, 0])[1])
d_hours_only = []
for h in range(23, -1, -1):
    t0 = (int(NOW) // 3600 - h) * 3600
    d_hours_only.append(sum(t0 <= t < t0 + 3600 for t in d_times))
d_last6 = sum(d_hours_only[-6:])
# 2026-11-09 (user): the chart shows deliveries to the NAS (rss/, scenes copied or updated, by status.json time)
# from every machine, split by the host that built them (status.host); dropped/incomplete folders are not counted.
_nas_del = []
_cut = NOW - 25 * 3600
for _s in os.listdir(NAS):
    if _s.startswith(("_", ".")):
        continue
    try:
        _t = os.stat(NAS / _s / "status.json").st_mtime
    except OSError:
        continue
    if _t < _cut:
        continue
    try:
        _hst = (NAS / _s / "status.host").read_text().strip()
    except OSError:
        _hst = ""
    _nas_del.append((_t, "D" if "rss-d" in _hst else "C" if "rss-c" in _hst else "other"))
hours = []
for h in range(23, -1, -1):
    t0 = (int(NOW) // 3600 - h) * 3600
    _in = [k for t, k in _nas_del if t0 <= t < t0 + 3600]
    hours.append({"hour": iso(t0), "delivered": len(_in), "D": _in.count("D"), "C": _in.count("C"), "other": _in.count("other")})

# --- C: soft-motion lane, export queue ---
c_out = sh("rss-c", "echo C14 $(ls -d /home/rss/gem_c14/results/*/status.json /home/rss/gem_c14b/results/*/status.json 2>/dev/null | wc -l); "
                    "cd /autodl-fs/data/rss/hosts/C/exportq && echo REQ $(ls *.req.json 2>/dev/null | wc -l) WORK $(ls *.work.json 2>/dev/null | wc -l) "
                    "DREQ $(ls *__codex.*.req.json 2>/dev/null | wc -l); echo HB $(cat heartbeat 2>/dev/null | cut -d. -f1); "
                    "ls diag_*.req.json diag_*.work.json 2>/dev/null")
g = lambda k: int((re.search(k + r" (\d+)", c_out) or [0, 0])[1])
c14_done, q_req, q_work, q_dreq, hb = g("C14"), g("REQ"), g("WORK"), g("DREQ"), g("HB")
in_diag = set(re.findall(r"diag_(.+?)\.(?:req|work)\.json", c_out))

# --- hand-fix list ---
hf = []
for line in open(S / "hand_fix.txt"):
    if not line.strip():
        continue
    s, _, note = line.strip().partition(" ")
    d = NAS / s
    if (d / "HANDFIX.md").exists():
        state = "Delivered"
    elif "[DROPPED" in note:
        state = "Dropped"
    elif "[PARKED" in note:
        state = "Parked"
    elif s in in_diag:
        state = "In diag"
    elif (d / "handfix" / "twin").exists() or (d / "handfix_wip" / "twin").exists():
        state = "Being fixed"
    elif re.match(r"(LIBRARY|EXPORTER)", note):
        state = "Needs library"
    else:
        state = "Waiting"
    kind = "screw seat" if re.search(r"seat", note, re.I) else "soft body" if re.search(r"cloth|soft|tag|foam", note, re.I) \
        else "library" if state == "Needs library" else "other"
    short = re.sub(r"\s*\[.*$", "", note)[:140]
    hf.append({"scene": s, "kind": kind, "state": state, "issue": short})
# delivered by hand fix today (HANDFIX.md on the NAS, also ones not on the list any more)
delivered = handfix_total
open_hf = sum(1 for r in hf if r["state"] not in ("Delivered", "Parked", "Dropped"))

ad_log = S / "autodeliver.log"
ad_last = open(ad_log).read().strip().splitlines()[-1] if ad_log.exists() and ad_log.stat().st_size else "No automatic deliveries yet"

c_cre = sh("rss-c-u", "echo CR $(ls ~/rss/results | wc -l) CD $(ls -d ~/rss/results/*/status.json 2>/dev/null | wc -l) CW $(pgrep -f '[r]unner.py --gpus 0,1' | wc -l)")
gc = lambda k: int((re.search(k + r" (\d+)", c_cre) or [0, 0])[1])
m1 = sh("rss-c-u", "echo MD $(ls -d /home/rss/mech1/results/*/status.json 2>/dev/null | wc -l) MW $(pgrep -f '[r]unner.py --retrofit /home/rss/mech1' | wc -l)")
gm = lambda k: int((re.search(k + r" (\d+)", m1) or [0, 0])[1])
# eval rebuilds (2026-11-06): the 124 benchmark scenes the old packager made rigid, rebuilt first on D, C (and E)
EVAL_IDS = [l.strip() for l in open(S / "eval_rebuild_ids.txt") if l.strip()] if (S / "eval_rebuild_ids.txt").exists() else []
_ev = " ".join(EVAL_IDS)
# per host: sources present, building now (result dir without status.json), finished (status.json)
_evcmd = ("n=0; b=0; fi=0; for s in " + _ev + "; do [ -d ~/rss/sources/$s ] && n=$((n+1)); for a in codex claude; do "
          "d=~/rss/results/${s}__$a; if [ -f $d/status.json ]; then fi=$((fi+1)); elif [ -d $d ]; then b=$((b+1)); fi; done; done; echo $n $b $fi")
ev = {}
for h, alias in (("D", "rss-d-u"), ("C", "rss-c-u"), ("E", "rss-e-u")):
    try:
        ev[h] = ([int(x) for x in sh(alias, _evcmd).split()[-3:] if x.isdigit()] + [0, 0, 0])[:3] if EVAL_IDS else [0, 0, 0]
    except Exception:
        ev[h] = [0, 0, 0]
# on the NAS: accepted = passed Isaac and not flagged (no NEEDS_REVIEW.md / KNOWN_FAILING.md); flagged = needs review
ev_ok = ev_flag = 0
for sid in EVAL_IDS:
    ic = NAS / sid / "isaac" / "isaac_check.json"
    if not ic.exists():
        continue
    if (NAS / sid / "NEEDS_REVIEW.md").exists() or (NAS / sid / "KNOWN_FAILING.md").exists():
        ev_flag += 1
        continue
    try:
        ev_ok += bool(json.load(open(ic)).get("ok"))
    except Exception:
        pass
ev_building = sum(v[1] for v in ev.values())
# printer latch lane (2026-11-07: moved from C to E, Claude Sonnet): delivered/failed from the shared digest,
# running from E's runner and its unfinished result dirs, cost from latch_lane/e_cost.txt
_dg = "/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/latch_lane_digest.txt"
try:
    _dl = open(_dg).read().splitlines()
except OSError:
    _dl = []
_last = {}  # latest outcome per scene (a second pass may deliver a scene that failed first)
for x in _dl:
    m = re.match(r"^\S+ \S+ (\S+) (DELIVERED|FAILED)", x)
    if m:
        _last[m.group(1)] = m.group(2)
l_done = sum(v == "DELIVERED" for v in _last.values())
l_fail = sum(v == "FAILED" for v in _last.values())
latch = sh("rss-e-u", "echo LW $(pgrep -f '[r]unner.py --retrofit /home/rss/latch1/' | wc -l) LB $(for d in /home/rss/latch1/results/*/; do [ -f $d/status.json ] || echo x; done | wc -l)")
gl = lambda k: int((re.search(k + r" (\d+)", latch) or [0, 0])[1])
try:
    l_cost = (re.search(r"TOTAL ([\d.]+) USD", open("/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/latch_lane/e_cost.txt").read()) or [0, "0"])[1]
except OSError:
    l_cost = "?"
e_w = sh("rss-e-u", "echo EW $(pgrep -f '[r]unner.py --queue.*--agents claude' | wc -l)")
gew = int((re.search(r"EW (\d+)", e_w) or [0, 0])[1])
_A = "/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/aux1/state"
def _n(d):
    try: return len(os.listdir(f"{_A}/{d}"))
    except OSError: return 0
def _done(kind):
    n = 0
    try:
        for f in os.listdir(f"{_A}/done"):
            n += open(f"{_A}/done/{f}").read().startswith(kind)
    except OSError: pass
    return n
_pg = lambda pat: subprocess.run(["pgrep", "-f", pat], capture_output=True).returncode == 0
aux = {"delivered": _done("delivered"), "needs_you": _done("needs_you"), "queued": _n("queued"),
       "working": _n("started") + _n("staged"), "loop": _pg("[a]ux_lane.py loop")}
try:
    _m = open("/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/azure_throttle.state").read().split()[0]
except OSError:
    _m = "?"
thr_prog = "D 7 / C 3 workers" if _m == "full" else ("D 6 / C 2 workers (stepped down)" if _m == "reduced" else "unknown")
thr_loop = _pg("[a]zure_throttle.sh loop")
try:
    _cr = json.load(open("/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/status/cloth_recheck.json"))
except (OSError, ValueError):
    _cr = {}
# 2026-11-07 ~18:10 UTC: combined library update (cloth + screw links + foam) deployed; re-export lane on E
_lf = "/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/libfix"
try:
    _ll = [x for x in open(f"{_lf}/libfix_reexport.log").read().splitlines() if re.search(r" lane\d ", x) and ": " in x and " done" not in x[-6:]]
except OSError:
    _ll = []
try:
    _lt = sum(1 for x in open(f"{_lf}/list.txt") if x.strip())
except OSError:
    _lt = 0
_lp = sum(": PASS" in x for x in _ll); _lfl = sum(": FAIL" in x for x in _ll)
_lrun = subprocess.run(["pgrep", "-f", "[l]ibfix_reexport.sh"], capture_output=True).stdout
if _lt:
    _cr = {"progress": f"Library update deployed 07 Nov 18:10 UTC. Re-export: {_lp} passed and replaced, {_lfl} still fail, {_lt - _lp - _lfl} to go (of {_lt})",
           "state": "Running" if _lrun else "Done",
           "detail": "19 stale passes + 3 foam stack scenes re-exported on E with the new library. Pass: new isaac/ (old kept as isaac.pre_libfix1107/, LIBFIX.md). "
                     "Fail where the old report said pass: KNOWN_FAILING.md (no stale pass left) and E's clean-up lane. "
                     "Screw-link scenes 019fd4de, 019fe064: scene fix staged, Isaac re-check on C, then auto-delivery."}

# --- 2026-11-09 (user): the page shows the new work: the 35 never-certified eval rebuilds and the 2 sim-vs-real
# clips of "Sim vs Real Comparison Videos 2". Rows go to handfix.json (the page's second table; id kept so the
# 15-min refresh is unchanged).
_ER = Path("/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/evalrebuild")
_new = [("simreal__cabinet_ego", "D", "Sim vs real (videos 2)"), ("simreal__pack_objects_ego", "C", "Sim vs real (videos 2)")] + \
       [(x.strip(), "D", "Eval rebuild (never certified)") for x in open(_ER / "d35.txt") if x.strip()] + \
       [(x.strip(), "C", "Eval rebuild (never certified)") for x in open(_ER / "c35.txt") if x.strip()]
_hostcmd = ("python3 - {ids} <<'PY'\n"
            "import json, os, sys\n"
            "R = os.path.expanduser('~/rss')\n"
            "for s in sys.argv[1:]:\n"
            "    r = f'{{R}}/results/{{s}}__codex'\n"
            "    if os.path.isfile(r + '/status.json'):\n"
            "        try:\n"
            "            j = json.load(open(r + '/status.json')); i = j.get('isaac') or {{}}\n"
            "            print(s, 'FIN', i.get('isaac_check_ok'), j.get('failure_category'), len(j.get('attempts') or []))\n"
            "        except Exception:\n"
            "            print(s, 'BUILD')\n"
            "    elif os.path.isdir(r):\n"
            "        print(s, 'BUILD')\n"
            "    elif os.path.isfile(f'{{R}}/sources/{{s}}/job.json'):\n"
            "        print(s, 'QUEUED')\n"
            "    elif os.path.isfile(f'{{R}}/sources/{{s}}/job.json.hold'):\n"
            "        print(s, 'HELD')\n"
            "    else:\n"
            "        print(s, 'NONE')\n"
            "PY")
_hst = {}
for _h, _alias in (("D", "rss-d-u"), ("C", "rss-c-u")):
    _ids = " ".join(sid for sid, h, _ in _new if h == _h)
    try:
        for _l in sh(_alias, _hostcmd.format(ids=_ids), 300).splitlines():
            _p = _l.split()
            if len(_p) >= 2 and _p[0].startswith(("egoinfinity__", "simreal__")):
                _hst[_p[0]] = _p[1:]
    except Exception:
        pass
prog = []
for sid, h, kind in _new:
    ic = NAS / sid / "isaac" / "isaac_check.json"
    st, det = "Waiting to push", "clip not on the machine yet"
    if ic.exists():
        try:
            okk = bool(json.load(open(ic)).get("ok"))
        except Exception:
            okk = False
        flagged = (NAS / sid / "NEEDS_REVIEW.md").exists() or (NAS / sid / "KNOWN_FAILING.md").exists()
        if okk and not flagged:
            st, det = "Delivered", "on the NAS, passes Isaac"
            if sid.startswith("simreal__"):
                v = sid.split("__", 1)[1]
                if (NAS.parent / "Sim vs Real Comparison Videos 2" / f"{v}_sim" / "DONE").exists():
                    det = f"on the NAS, passes Isaac; copied to Sim vs Real Comparison Videos 2/{v}_sim"
        else:
            st, det = "Failed", "delivered but " + ("flagged for review" if flagged else "fails Isaac") + "; in E's clean-up lane"
    else:
        hs = _hst.get(sid, [])
        if hs[:1] == ["FIN"]:
            ok_, cat, natt = (hs[1:] + ["", "", ""])[:3]
            if cat == "content_blocked":
                st, det = "Failed", "Azure's content filter blocked the build (an empty build; not copied)"
            elif ok_ == "True":
                st, det = "Passed", f"passed Isaac on {h}; being copied to the NAS"
            else:
                st, det = "Failed", f"failed Isaac after {natt} attempt(s) ({cat}); goes to E's clean-up lane"
        elif hs[:1] == ["BUILD"]:
            st, det = "Building", f"Codex is building it on {h}"
        elif hs[:1] == ["QUEUED"]:
            st, det = "Queued", f"released on {h}, waiting for a free worker"
        elif hs[:1] == ["HELD"]:
            st, det = "Queued", f"on {h}, held until the feeder releases it"
    prog.append({"scene": sid, "kind": kind, "state": st, "issue": det, "host": h})
_pc = lambda kind, st: sum(1 for r in prog if r["kind"].startswith(kind) and r["state"] == st)
lanes = [
    {"lane": "Eval rebuilds (benchmark, first)", "host": "D, C",
     "progress": f"{ev_ok} of {len(EVAL_IDS)} done and accepted; {ev_flag} flagged for re-run; {ev_building} building now",
     "state": "Done" if EVAL_IDS and ev_ok >= len(EVAL_IDS) else "Running",
     "detail": f"Accepted = passed Isaac and not flagged for review. Building now: D {ev['D'][1]}, C {ev['C'][1]}. Builds that fail all 3 attempts go to E's clean-up lane. Corrected brief (rigid stays rigid, shapes match the video) and fidelity checks since 07 Nov 00:30 UTC"},
    {"lane": "E clean-up lane (automatic fixes)", "host": "E",
     "progress": f"{aux['delivered']} fixed and delivered; {aux['working']} being fixed; {aux['queued']} queued; {aux['needs_you']} need you",
     "state": "Running" if aux["loop"] else "Stopped",
     "detail": "Claude Opus fixes what slips through: eval builds that failed all 3 Codex attempts, delivered scenes that fail Isaac or are flagged NEEDS_REVIEW by the pipeline. One attempt each; anything it cannot fix goes to NEEDS_YOU_weekend.md (scratchpad)."},
    {"lane": "Azure throttle", "host": "D, C", "progress": thr_prog, "state": "Running" if thr_loop else "Stopped",
     "detail": "Codex workers D 7 / C 3 to fill idle Azure time; steps down to D 6 / C 2 on rate-limit errors (3+ sessions in 30 min), back up after 2 h without errors."},
    {"lane": "C scene creation", "host": "C", "progress": f"{gc('CD')} finished, {gc('CR') - gc('CD')} building",
     "state": "Running" if gc("CW") else "Stopped", "detail": "3 Codex workers, tiled renderer; same prompt and gates as D"},
    {"lane": "D scene creation", "host": "D", "progress": f"{d_results} results, {d_last6} in the last 6 h",
     "state": "Running" if d_workers else "Stopped", "detail": f"{d_workers} workers, load {d_load:.0f} on 51 cores"},
    {"lane": "Export service", "host": "C", "progress": f"{q_work} running, {q_req} waiting ({q_dreq} from D)",
     "state": "Running" if NOW - hb < 120 else "Stopped", "detail": "GPU 2 serves D first, hand-fix diags when D is idle"},
    {"lane": "Eval rebuilds: 35 never certified", "host": "D, C",
     "progress": f"{_pc('Eval', 'Delivered')} delivered, {_pc('Eval', 'Passed')} passed (copying), {_pc('Eval', 'Building')} building, {_pc('Eval', 'Queued')} queued, {_pc('Eval', 'Failed')} failed, {_pc('Eval', 'Waiting to push')} still to push",
     "state": "Done" if _pc('Eval', 'Delivered') + _pc('Eval', 'Failed') == 35 else "Running",
     "detail": "Eval scenes the old packager never certified (its own validation failed), rebuilt by RSS (user OK 2026-11-09): D 27, C 8, ahead of normal intake. Each scene's state is in the table below."},
    {"lane": "Sim vs real (videos 2)", "host": "D, C",
     "progress": f"{_pc('Sim', 'Delivered')} of 2 delivered; {_pc('Sim', 'Building')} building, {_pc('Sim', 'Queued')} queued",
     "state": "Done" if _pc('Sim', 'Delivered') == 2 else "Running",
     "detail": "cabinet_ego on D, pack_objects_ego on C (4K clips at 896x504). A passing twin is copied next to its video in Sim vs Real Comparison Videos 2/<video>_sim."},
]

summary = [{
    "nas_scenes": len(scenes), "nas_usable": usable, "d_results": d_results, "d_last6h": d_last6,
    "handfix_open": open_hf, "handfix_delivered": delivered, "softmotion_done": c14_done, "softmotion_total": 54,
    "eval_accepted": ev_ok, "eval_total": len(EVAL_IDS), "needs_you": aux["needs_you"],
    "evalnew_done": _pc("Eval", "Delivered"), "evalnew_total": 35, "evalnew_building": _pc("Eval", "Building"),
    "simreal_done": _pc("Sim", "Delivered"), "simreal_total": 2,
    "updated": iso(NOW),
}]
for name, rows in (("summary", summary), ("lanes", lanes), ("handfix", prog), ("d_hourly", hours)):
    json.dump(rows, open(OUT / f"{name}.json", "w"), indent=1)
print(json.dumps(summary[0]))
