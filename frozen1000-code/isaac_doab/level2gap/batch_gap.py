"""Fleet batch for the graph-as-policy Level 2 operator. NOT started fleet-wide without the user's OK.

Three phases, all state in the bucket (gs://rss-frozen1000-sync/level2gap/), so any doability VM can join:

  plan    <rss venv python> batch_gap.py plan SCENE ... | --all  [--merged rescore_merged.json]
          plan_level2op.py --by-action per scene (one strict group per still-missing by-action group), minus groups
          already shown in rescore_merged.json; plus one job per moved Level 2 predicate (task level2_checks_*,
          plan_moved.py, K after the L1 groups); writes level2gap/queue.tsv (sid<TAB>K) and level2gap/plan.tsv.
  author  <rss venv python> batch_gap.py author [--key k1.env] [--limit N]
          per scene in the queue: scene_facts.py (all its targets) + author.py (ONE Claude call, one repair turn at
          most); uploads level2gap/graphs/<sid>/{facts.json,workflow.json,author.json}. Claimed per scene. CPU only.
  run     <rss venv python> batch_gap.py run [--slots 6] [--record] [--max-jobs N]
          worker loop on THIS VM: while a job is unclaimed and fewer than --slots run_gap.py are running here, claim
          level2gap/claims/<sid>__g<K> (create-only, atomic: --if-generation-match=0), fetch the scene graph, run
          run_gap.py --upload. Each run holds one Isaac slot (~/rss/isaac/bin/python flock). Exits when the queue is
          exhausted and its children are done. Never stops or creates VMs.
  status  prints queue / claimed / done / pass counts and the authoring cost so far.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HOME = Path.home()
RSS = HOME / "rss"
HERE = Path(__file__).resolve().parent
B = "gs://rss-frozen1000-sync"
Q = os.environ.get("LEVEL2GAP_Q", f"{B}/level2gap")  # validation runs use a separate prefix
RSS_PY = str(RSS / "robosimstudio" / ".venv" / "bin" / "python")
ISAAC_REAL = str(RSS / "isaac" / "bin" / "python.real")
ROOT = RSS / "doab_level2gap"


def sh(cmd, **kw):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)


def gcat(url):
    r = sh(["gcloud", "storage", "cat", url])
    return r.stdout if r.returncode == 0 else None


def claim(name):
    r = subprocess.run(["gcloud", "storage", "cp", "--if-generation-match=0", "-", f"{Q}/claims/{name}"],
                       input=f"{os.uname().nodename} {int(time.time())}\n", capture_output=True, text=True)
    return r.returncode == 0


def plan(a):
    scenes = a.scenes
    if a.all:
        scenes = [p.rstrip("/").rsplit("/", 1)[-1] for p in sh(["gcloud", "storage", "ls", f"{B}/to_gcp/doability/"]).stdout.split()]
    all_scenes = list(scenes)   # moved Level 2 groups are planned for every scene, all-L1-shown ones included
    # rescore_merged.json (merge_rescore.py, fleet-wide): scenes whose by-action groups are all shown (strict palm
    # rule) are dropped; per-group filtering is plan_level2op.py's (bucket L2a runs + this VM's runs)
    if a.merged and Path(a.merged).exists():
        m = json.loads(Path(a.merged).read_text())
        rows = m.values() if isinstance(m, dict) else m
        done = {r["scene"] for r in rows if isinstance(r, dict)
                and (r.get("by_action__palm_strict") or {}).get("all_shown")}
        scenes = [s for s in scenes if s not in done]
        print(json.dumps({"dropped_all_shown": len(done)}), file=sys.stderr)
    ROOT.mkdir(parents=True, exist_ok=True)
    qf, pf = ROOT / "batch_queue.tsv", ROOT / "batch_plan.tsv"
    n = max(1, a.chunks)
    parts = [scenes[i::n] for i in range(n)]
    procs = []
    for i, part in enumerate(parts):
        if part:
            procs.append((i, subprocess.Popen([RSS_PY, str(RSS / "plan_level2op.py"), *part, "--queue",
                                               str(qf) + f".{i}", "--plan", str(pf) + f".{i}"],
                                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)))
    ql, pl = [], []
    for i, p in procs:
        out, err = p.communicate()
        if p.returncode:
            print(f"chunk {i} failed: {err[-500:]}", file=sys.stderr)
        for f_, acc in ((Path(str(qf) + f".{i}"), ql), (Path(str(pf) + f".{i}"), pl)):
            if f_.exists():
                acc += [ln for ln in f_.read_text().splitlines() if ln.strip()]
    # scenes without Level 2 / 2a runs: all by-action groups (plan_all.py), chunked the same way
    unres = [x.split("\t")[0] for x in pl if "\tUNRESOLVED" in x]
    if unres:
        parts = [unres[i::n] for i in range(n)]
        procs = [(i, subprocess.Popen([RSS_PY, str(HERE / "plan_all.py"), str(qf) + f".all{i}", *part],
                                      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True))
                 for i, part in enumerate(parts) if part]
        for i, p in procs:
            out, err = p.communicate()
            print(out.strip() or err[-300:], file=sys.stderr)
            f_ = Path(str(qf) + f".all{i}")
            if f_.exists():
                ql += [ln for ln in f_.read_text().splitlines() if ln.strip()]
    # moved Level 2 predicates: their own groups after the L1 groups (L1 numbering unchanged)
    parts = [all_scenes[i::n] for i in range(n)]
    procs = [(i, subprocess.Popen([RSS_PY, str(HERE / "plan_moved.py"), str(qf) + f".moved{i}", *part],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True))
             for i, part in enumerate(parts) if part]
    for i, p in procs:
        out, err = p.communicate()
        print(out.strip() or err[-300:], file=sys.stderr)
        for f_, acc in ((Path(str(qf) + f".moved{i}"), ql), (Path(str(qf) + f".moved{i}.plan"), pl)):
            if f_.exists():
                acc += [ln for ln in f_.read_text().splitlines() if ln.strip() and ln not in acc]
    qf.write_text("\n".join(ql) + "\n")
    pf.write_text("\n".join([pl[0]] + [x for x in pl if not x.startswith("scene\t")]) + "\n" if pl else "")
    lines = ql
    sh(["gcloud", "storage", "cp", qf, f"{Q}/queue.tsv"])
    sh(["gcloud", "storage", "cp", pf, f"{Q}/plan.tsv"])
    print(json.dumps({"scenes": len(scenes), "jobs": len(lines), "queue": f"{Q}/queue.tsv"}))


def queue():
    txt = gcat(f"{Q}/queue.tsv") or ""
    out = []
    for ln in txt.splitlines():
        if "\t" in ln:
            s, k = ln.split("\t")[:2]
            out.append((s.strip(), int(k)))
    return out


def merge_graph(wf0, f0, wf1, f1):
    """Add the chains of wf1 (authored for f1's targets) to the scene graph wf0: g<K>_* nodes, their conditional
    edges and subgraphs (renamed on a name clash). Facts: f1's (current scene) with the union of the targets."""
    wf = json.loads(json.dumps(wf0))
    ren = {}
    for sn, sg in (wf1.get("subgraphs") or {}).items():
        nn = sn
        while nn in wf["subgraphs"]:
            nn = "m_" + nn
        ren[sn] = nn
        wf["subgraphs"][nn] = sg
    for nn, nd in (wf1.get("nodes") or {}).items():
        nd = dict(nd)
        if nd.get("type") == "subgraph":
            nd["ref"] = ren.get(nd.get("ref"), nd.get("ref"))
        wf["nodes"][nn] = nd
    wf.setdefault("conditional_edges", {}).update(wf1.get("conditional_edges") or {})
    wf.setdefault("meta", {})["grippers"] = max(int((wf0.get("meta") or {}).get("grippers") or 1),
                                                 int((wf1.get("meta") or {}).get("grippers") or 1))
    wf["meta"]["merged_targets"] = sorted(set((wf["meta"].get("merged_targets") or []) + list(f1["target_groups"])))
    f = dict(f1)
    old = [t for t in f0.get("targets") or [] if t["group"] not in f1["target_groups"]]
    f["targets"] = old + list(f1["targets"])
    f["target_groups"] = sorted({t["group"] for t in f["targets"]})
    return wf, f


def author(a):
    jobs = queue()
    by = {}
    for s, k in jobs:
        by.setdefault(s, []).append(k)
    n = 0
    for sid, ks in by.items():
        if a.limit and n >= a.limit:
            break
        wf_old = gcat(f"{Q}/graphs/{sid}/workflow.json")
        f_old = None
        if wf_old is not None:
            # already authored: author only queued groups the graph lacks (moved Level 2 groups added later), and
            # merge their chains into the scene graph
            try:
                f_old = json.loads(gcat(f"{Q}/graphs/{sid}/facts.json") or "{}")
            except Exception:  # noqa: BLE001
                continue
            miss = sorted(set(ks) - set(f_old.get("target_groups") or []))
            if not miss or not claim(f"{sid}__author_k{'-'.join(map(str, miss))}"):
                continue
            ks = miss
        elif not claim(f"{sid}__author"):
            continue
        n += 1
        gdir = ROOT / sid / ("graph" if f_old is None else "graph_add")
        gdir.mkdir(parents=True, exist_ok=True)
        work = ROOT / f"{sid}__author"
        sys.path[:0] = [str(RSS / "isaac_doab" / "level2"), str(RSS)]
        import planner as PL
        cache = RSS / "doab_level2op" / "_plan_cache" / sid      # bundles plan_level2op / plan_all already pulled
        if (cache / "twin" / "task.json").exists() and (cache / "isaac" / "manifest.json").exists():
            twin, bundle = cache / "twin", cache / "isaac"
            goal = gdir / "level1_goal.json"
            if not goal.exists():
                sh(["gcloud", "storage", "cp", f"{B}/from_gcp/doability_level1/{sid}/doability/goal.json", goal])
        else:
            try:
                twin, bundle, goal, _ = PL.fetch_inputs(sid, work)
            except SystemExit as exc:
                print(json.dumps({"sid": sid, "error": str(exc)[:300]}), flush=True)
                continue
        r = sh([RSS_PY, HERE / "scene_facts.py", twin, bundle, gdir / "facts.json", "--goal", goal,
                "--targets", ",".join(map(str, sorted(ks))), "--sid", sid])
        if r.returncode:
            print(json.dumps({"sid": sid, "error": "facts: " + r.stderr[-300:]}), flush=True)
            continue
        r = sh([ISAAC_REAL, HERE / "author.py", gdir / "facts.json", gdir, "--key", a.key, "--effort", a.effort])
        print(r.stdout.strip()[-400:] or r.stderr[-400:], flush=True)
        if f_old is not None and (gdir / "workflow.json").exists():
            wf, f = merge_graph(json.loads(wf_old), f_old, json.loads((gdir / "workflow.json").read_text()),
                                json.loads((gdir / "facts.json").read_text()))
            mdir = ROOT / sid / "graph"
            mdir.mkdir(parents=True, exist_ok=True)
            (mdir / "workflow.json").write_text(json.dumps(wf, indent=1))
            (mdir / "facts.json").write_text(json.dumps(f, indent=1, default=str))
            rr = sh([ISAAC_REAL, HERE / "graph_check.py", mdir, mdir / "facts.json"])
            try:
                ok_ = json.loads(rr.stdout).get("ok")
            except Exception:  # noqa: BLE001
                ok_ = False
            if not ok_:
                print(json.dumps({"sid": sid, "error": "merged graph invalid: " + rr.stdout[-300:]}), flush=True)
                continue
            sh(["cp", gdir / "author.json", mdir / f"author_k{'-'.join(map(str, ks))}.json"])
            gdir = mdir
        for f in ["facts.json", "workflow.json", "author.json"] + [p_.name for p_ in gdir.glob("author_k*.json")]:
            if (gdir / f).exists():
                sh(["gcloud", "storage", "cp", gdir / f, f"{Q}/graphs/{sid}/{f}"])


def running_here():
    # anchored at the interpreter: does not match the bash -c wrappers or an ssh shell carrying the same text
    r = sh(["pgrep", "-f", r"^\S*python\S* \S*isaac_doab/level2gap/run_gap\.py "])
    return len([x for x in r.stdout.split() if x.strip()])


def target_checks(f, k):
    """The check dicts of group k in facts f (Level 1 indices, or a moved group's own checks)."""
    t = next((x for x in f.get("targets") or [] if x.get("group") == k), None)
    if t and t.get("kind") == "moved":
        return list(t.get("moved_checks") or [])
    m = next((x for x in f.get("moved_groups") or [] if x.get("group") == k), None)
    if m is not None:
        return list(m.get("checks") or [])
    idx = (t or {}).get("checks") or (f.get("strict_groups") or [[]])[k]
    return [f["checks"][i] for i in idx]


def film_gated(sid, gdir, k, film_scenes):
    """A bag/film operation of a film re-export scene: run it only on an ACCEPTED re-export
    (gs://.../film_reexport/out/<sid>/ACCEPTED), coordinator 2026-11-12."""
    if sid not in film_scenes:
        return False
    try:
        f = json.loads((gdir / "facts.json").read_text())
    except Exception:  # noqa: BLE001
        return True
    for c in target_checks(f, k):
        args = (c.get("args") or {})
        for key in ("a", "b"):
            v = args.get(key)
            if isinstance(v, str):
                if (f["objects"].get(v) or {}).get("kind", "rigid") != "rigid":
                    return True
                if (f["mechanisms"].get(v) or {}).get("type") == "seal":
                    return True
    return False


BAD_EVAL = {"53025162"}   # doab_eval versions that read containment-in-a-named-region as UNMEASURABLE


def eval_md5():
    try:
        import hashlib
        return hashlib.md5((RSS / "isaac_doab" / "doab_eval.py").read_bytes()).hexdigest()[:8]
    except OSError:
        return ""


def region_containment(gdir, k):
    """The op's checks include containment against a named task region (deferred while BAD_EVAL is installed)."""
    try:
        f = json.loads((gdir / "facts.json").read_text())
    except Exception:  # noqa: BLE001
        return False
    regions = set(f.get("region_names") or [])
    return any(c.get("measure") == "containment" and isinstance((c.get("args") or {}).get("b"), str)
               and (c.get("args") or {}).get("b") in regions for c in target_checks(f, k))


def film_accepted(sid):
    return sh(["gcloud", "storage", "ls", f"{B}/film_reexport/out/{sid}/ACCEPTED"]).returncode == 0


def free_slots(n=None):
    """Isaac slots whose flock (/tmp/isaac_slot_<i>) is free right now."""
    if n is None:
        n = int(os.environ.get("DOAB_ISAAC_SLOTS") or max(1, min(8, (os.cpu_count() or 32) // 4)))
    free = 0
    for i in range(n):
        r = sh(["flock", "-n", f"/tmp/isaac_slot_{i}", "true"])
        free += r.returncode == 0
    return free


def level1_busy():
    """Any dq/dqq session (Level 1 or other agent work) or warm worker on this VM: do not take its slots."""
    r = sh(["pgrep", "-f", r"^\S*python\S* \S*(dq|dqq|warm_worker)\.py "])
    return bool(r.stdout.split())


class Backfill:
    """Fleet backfill rule (coordinator, 2026-11-13). Start a gap op only when
    * free = cap - (ALL Isaac sessions on the VM: L1, fix, film, gallery, gap) >= 1, cap 4 (16 CPU) / 8 (32 CPU);
    * GPU utilisation averaged over the last 2 min < 90 %;
    * no higher-priority job is waiting for an Isaac slot (a slot wrapper still in bash, not ours).
    GPU back-off: utilisation >= 97 % for 10 min -> this VM's cap - 1 (sticky). Gap jobs never preempt anything."""

    def __init__(self):
        ncpu = os.cpu_count() or 32
        self.cap = int(os.environ.get("DOAB_ISAAC_SLOTS") or (4 if ncpu <= 16 else 8))
        # ABSOLUTE gap cap, always (coordinator 2026-11-14, l4e load 75/32): 3 on a 32-core VM, 2 on a 16-core VM;
        # no new op while the 1-min load is above 1.2 x cores
        self.ncpu = ncpu
        self.abs_cap = int(os.environ.get("LEVEL2GAP_ABS_CAP") or (2 if ncpu <= 16 else 3))
        self.samples = []          # (t, util %)
        self.high_since = None

    def gpu(self):
        r = sh(["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"])
        try:
            u = max(float(x) for x in r.stdout.split())
        except ValueError:
            u = 0.0
        now = time.time()
        self.samples = [(t, v) for t, v in self.samples if now - t < 600] + [(now, u)]
        if u >= 97:
            self.high_since = self.high_since or now
            if now - self.high_since >= 600 and self.cap > 1:
                self.cap -= 1
                self.high_since = now
                print(json.dumps({"t": time.strftime("%H:%M"), "gpu_backoff": "cap -1", "cap": self.cap}), flush=True)
        else:
            self.high_since = None
        recent = [v for t, v in self.samples if now - t < 120]
        return sum(recent) / len(recent)

    def sessions(self):
        """(isaac sessions of others, our gap jobs, others waiting for a slot)"""
        ps = sh(["ps", "-eo", "args"]).stdout.splitlines()
        isaac = [p for p in ps if "isaac/bin/python.real" in p]
        others = [p for p in isaac if "level2gap" not in p]
        import re
        shells = ("grep", "bash -c", "/bin/bash -c", "sh -c", "/bin/sh -c", "timeout ", "ssh")
        # any non-gap Isaac job still in the slot wrapper (~/rss/isaac/bin/python, a bash script) = waiting,
        # whatever launched it
        waiting = [p for p in ps if "/rss/isaac/bin/python " in p and "python.real" not in p
                   and "level2gap" not in p and not p.startswith(shells)]
        # the evaluator's regression suite gates fleet fixes: always yield to it (coordinator 2026-11-13)
        self.suite = any(re.search(r"run_suite\.py|/regress/|\bregress", p) for p in ps
                         if not p.startswith(shells) and "level2gap" not in p)
        # Level 1 work on this VM (level1.py Isaac runs, dq/dqq drivers, K re-score): at most LEVEL2GAP_CAP_WITH_L1
        # (default 2) gap ops here (coordinator 2026-11-14, l4d load 78/32 cores)
        self.l1 = any(re.search(r"isaac_doab/level1\.py|(^|[/ ])dqq?\.py ", p) for p in ps
                      if not p.startswith(shells) and "level2gap" not in p)
        mine = running_here()
        # EVERY Level 2 Isaac run on this VM counts against the gap caps (coordinator 2026-11-14, l4d load 54: dev
        # runs under doab_level2gap/dev, fixer shadow runs and parkfix runs were invisible here and stacked past the
        # cap): level2.py / level2_parkfix.py processes that are not one of our own gap jobs, plus dev cap-wait
        # claims (l2g_capwait.sh stamps < 2 min old, not yet an Isaac process)
        l2_isaac = [p for p in isaac if re.search(r"level2/level2\.py|level2gap/level2_parkfix\.py", p)]
        ours = [p for p in l2_isaac if re.search(r"doab_level2gap/(?!dev/)", p)]
        cd = os.path.expanduser("~/rss/doab_level2gap/dev/.l2g_cap")
        claims = 0
        try:
            claims = sum(1 for f in os.listdir(cd) if f.startswith("claim.")
                         and time.time() - os.path.getmtime(os.path.join(cd, f)) < 120)
        except OSError:
            pass
        self.l2_other = len(l2_isaac) - len(ours) + claims
        # Priority (user decision 2026-11-13): rebuilds, run_suite gate, fixer, Level 1 (dq/dqq/el1job), film
        # re-export, gallery, then level2gap. A live higher-priority driver reserves the slots it may claim, even
        # between its Isaac calls: dqq -> its --slots, a lone dq.py / el1job.py / film worker / gallery job -> 1.
        demand = 0
        dqq_kids = 0
        for p in ps:
            if p.startswith(shells) or "level2gap" in p:
                continue
            m = re.match(r"^\S*python\S* (?:\S*/)?dqq\.py .*--slots (\d+)", p)
            if m:
                demand += int(m.group(1))
                dqq_kids += int(m.group(1))
            elif re.match(r"^\S*python\S* (?:\S*/)?(el1job|rebuild\w*|gallery\w*|render_gallery\w*)\.py ", p):
                demand += 1
            elif re.match(r"^\S*python\S* -m rss_isaac_export(\.roundtrip)? ", p):
                demand += 1
        lone_dq = sum(1 for p in ps if re.match(r"^\S*python\S* \S*/dq\.py ", p))
        demand += max(0, lone_dq - dqq_kids)
        self.demand = demand
        # rss-fix-l4i: 4 slots always reserved for run_suite.py (user decision 2026-11-13)
        self.reserve = int(os.environ.get("LEVEL2GAP_RESERVE") or (4 if os.uname().nodename == "rss-fix-l4i" else 0))
        return max(len(others), demand), mine, len(waiting)

    def ok(self):
        others, mine, waiting = self.sessions()
        util = self.gpu()
        free = self.cap - getattr(self, "reserve", 0) - others - mine
        now = time.time()
        if waiting:
            self.last_wait = now
        # after a higher-priority job had to wait, keep one extra slot free for 30 min so it gets in first
        need = 2 if now - getattr(self, "last_wait", 0) < 1800 else 1
        why = None
        hold = os.environ.get("LEVEL2GAP_HOLD") or os.path.expanduser("~/rss/doab_level2gap/HOLD")
        if os.path.exists(hold):
            # a HOLD file (e.g. evaluator 2 before a gate on l4i, coordinator 2026-11-14): no new starts; running
            # ops finish
            why = f"HOLD file {hold} present: no new starts"
        elif getattr(self, "suite", False):
            why = "regression suite (run_suite.py / regress) running: yielding"
            self.last_wait = now
        elif mine + getattr(self, "l2_other", 0) >= self.abs_cap:
            why = f"absolute Level 2 cap {self.abs_cap} reached (gap {mine}, other level2 runs {getattr(self, 'l2_other', 0)})"
        elif os.getloadavg()[0] > 1.2 * self.ncpu:
            why = f"load {os.getloadavg()[0]:.0f} > 1.2 x {self.ncpu} cores"
        elif getattr(self, "l1", False) and mine + getattr(self, "l2_other", 0) >= int(os.environ.get("LEVEL2GAP_CAP_WITH_L1") or 2):
            why = (f"Level 1 running here: Level 2 capped at {os.environ.get('LEVEL2GAP_CAP_WITH_L1') or 2} "
                   f"(gap {mine}, other level2 runs {getattr(self, 'l2_other', 0)})")
        elif free < need:
            why = f"free {free} < {need} (cap {self.cap}, reserve {getattr(self, 'reserve', 0)}, higher-prio {others}, gap {mine})"
        elif util >= 90:
            why = f"gpu {util:.0f}% (2-min mean)"
        elif waiting:
            why = f"{waiting} higher-priority job(s) waiting for a slot"
        return why is None, why


def run(a):
    started, procs = 0, []
    LOG = ROOT / "batch_logs"
    LOG.mkdir(parents=True, exist_ok=True)
    film_scenes = set((gcat(f"{Q}/film_scenes.txt") or "").split())
    t_end = time.time() + a.hours * 3600
    bf = Backfill() if a.backfill else None
    if bf:
        print(json.dumps({"backfill": True, "cap": bf.cap}), flush=True)
    while time.time() < t_end:
        jobs = queue()
        done = {u.rstrip("/").rsplit("/", 1)[-1] for u in sh(["gcloud", "storage", "ls", f"{Q}/done/"]).stdout.split()}
        claimed = {u.rstrip("/").rsplit("/", 1)[-1] for u in sh(["gcloud", "storage", "ls", f"{Q}/claims/"]).stdout.split()}
        todo = [(s, k) for s, k in jobs if f"{s}__g{k}" not in done and f"{s}__g{k}" not in claimed]
        # film scenes without an ACCEPTED re-export go last (their results would be "pre-film bundle"), 2026-11-13
        acc = {u.rstrip("/").rsplit("/", 2)[-2] for u in
               sh(["gcloud", "storage", "ls", f"{B}/film_reexport/out/*/ACCEPTED"]).stdout.split()}
        todo.sort(key=lambda sk: (sk[0] in film_scenes and sk[0] not in acc))
        # one listing per scan instead of a gcloud cat per job (each gcloud call ~1/3 core; coordinator 2026-11-14)
        authored = {u.rstrip("/").rsplit("/", 2)[-2] for u in
                    sh(["gcloud", "storage", "ls", f"{Q}/graphs/*/workflow.json"]).stdout.split()}
        synced = set()
        deferred = 0
        for sid, k in todo:
            if a.max_jobs and started >= a.max_jobs:
                break
            last_why = None
            while True:
                procs = [p for p in procs if p.poll() is None]
                if bf is not None:
                    go, why = bf.ok()
                    if go:
                        break
                    if why != last_why:
                        print(json.dumps({"t": time.strftime("%H:%M"), "wait": why}), flush=True)
                        last_why = why
                    time.sleep(15)
                    continue
                busy = a.only_if_idle and (level1_busy() or free_slots() < 2)
                if running_here() < a.slots and not busy:
                    break
                time.sleep(30)
            gdir = ROOT / sid / "graph"
            gdir.mkdir(parents=True, exist_ok=True)
            if sid not in authored:
                continue                                   # not authored yet: next scan
            if sid not in synced:
                sh(["gcloud", "storage", "rsync", f"{Q}/graphs/{sid}", gdir])
                synced.add(sid)
            if eval_md5() in BAD_EVAL and region_containment(gdir, k):
                deferred += 1
                continue                                   # evaluator hotfix pending (coordinator 2026-11-13)
            if film_gated(sid, gdir, k, film_scenes) and sid not in acc:
                deferred += 1
                continue                                   # bag op: wait for the ACCEPTED film re-export
            if not claim(f"{sid}__g{k}"):
                continue
            cmd = [RSS_PY, HERE / "run_gap.py", sid, k, "--graph", gdir, "--upload", "--repeats", a.repeats] \
                + (["--record"] if a.record else []) + (["--park-fix"] if a.park_fix else [])
            sh_ = f"{' '.join(map(str, cmd))} > {LOG}/{sid}__g{k}.log 2>&1; " \
                  f"gcloud storage cp -q {ROOT}/{sid}__g{k}/result.json {Q}/done/{sid}__g{k}"
            procs.append(subprocess.Popen(["bash", "-c", sh_], start_new_session=True))
            started += 1
            print(json.dumps({"t": time.strftime("%H:%M"), "started": f"{sid}__g{k}", "n": started}), flush=True)
            time.sleep(a.stagger)
        procs = [p for p in procs if p.poll() is None]
        if not todo and not procs:
            break
        print(json.dumps({"t": time.strftime("%H:%M"), "scan": len(todo), "deferred_film": deferred,
                          "running": len(procs)}), flush=True)
        time.sleep(300)
    for p in procs:
        p.wait()
    print(json.dumps({"worker_done": os.uname().nodename, "started": started}), flush=True)


def status(a):
    jobs = queue()
    claims = sh(["gcloud", "storage", "ls", f"{Q}/claims/"]).stdout.split()
    done = [u for u in sh(["gcloud", "storage", "ls", f"{Q}/done/"]).stdout.split() if u.strip()]
    ps = pr = 0
    labels = {}
    for u in done:
        try:
            j = json.loads(gcat(u) or "{}")
        except Exception:  # noqa: BLE001
            continue
        ps += bool(j.get("pass_strict"))
        pr += bool(j.get("pass_relaxed"))
        if not j.get("pass_strict"):
            labels[j.get("failure_label")] = labels.get(j.get("failure_label"), 0) + 1
    cost = 0.0
    for u in sh(["gcloud", "storage", "ls", f"{Q}/graphs/*/author.json"]).stdout.split():
        try:
            cost += float(json.loads(gcat(u) or "{}").get("cost_usd") or 0)
        except Exception:  # noqa: BLE001
            pass
    triv = []
    for u in done:
        try:
            j = json.loads(gcat(u) or "{}")
        except Exception:  # noqa: BLE001
            continue
        if j.get("failure_label") == "start_trivial":
            triv.append(f"{j.get('scene')}\t{j.get('group')}\t{j.get('operation')}")
    subprocess.run(["gcloud", "storage", "cp", "-", f"{Q}/start_trivial.tsv"], input="\n".join(triv) + "\n",
                   capture_output=True, text=True)
    print(json.dumps({"jobs": len(jobs), "claimed": len([c for c in claims if "__author" not in c]),
                      "done": len(done), "pass_strict": ps, "pass_relaxed": pr, "fail_labels": labels,
                      "author_cost_usd": round(cost, 2), "start_trivial": len(triv)}, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("scenes", nargs="*"); p.add_argument("--all", action="store_true")
    p.add_argument("--merged", default=None)
    p.add_argument("--chunks", type=int, default=6, help="parallel plan_level2op.py processes")
    p = sub.add_parser("author"); p.add_argument("--key", default=str(HOME / ".claude-rss" / "k1.env"))
    p.add_argument("--effort", default="medium"); p.add_argument("--limit", type=int, default=0)
    p = sub.add_parser("run"); p.add_argument("--slots", type=int, default=6); p.add_argument("--record", action="store_true")
    p.add_argument("--max-jobs", type=int, default=0)
    p.add_argument("--park-fix", action="store_true", help="opt-in level2_parkfix.py harness copy")
    p.add_argument("--repeats", type=int, default=2)
    p.add_argument("--hours", type=float, default=48.0, help="stop starting jobs after this long")
    p.add_argument("--backfill", action="store_true",
                   help="fleet backfill rule (Backfill): cap - all Isaac sessions >= 1, GPU < 90 %, nobody waiting")
    p.add_argument("--only-if-idle", action="store_true",
                   help="borrowed VM: start a job only while no dq/dqq/warm_worker session runs and >= 2 slots are free"); p.add_argument("--stagger", type=float, default=30.0)
    sub.add_parser("status")
    a = ap.parse_args()
    {"plan": plan, "author": author, "run": run, "status": status}[a.cmd](a)


if __name__ == "__main__":
    main()
