# tally.py (L2g): pass counts of level2gap done/ with ONE gcloud cat, + level2_checks totals, + screw-provisional audit
# usage: python3 tally.py [--screw-list out.tsv] [idlist ...]
import json, subprocess, sys, collections, re
Q = "gs://rss-frozen1000-sync/level2gap"
args = sys.argv[1:]
screw_out = None
if args[:1] == ["--screw-list"]:
    screw_out, args = args[1], args[2:]
_r = subprocess.run(["nice", "-n", "15", "gcloud", "storage", "cat", f"{Q}/done/*"], capture_output=True, text=True)
txt = _r.stdout
_nls = subprocess.run(["gcloud", "storage", "ls", f"{Q}/done/"], capture_output=True, text=True).stdout.split()
if _r.returncode != 0 or _r.stderr.strip():
    sys.exit(f"tally: gcloud cat FAILED rc={_r.returncode}: {_r.stderr.strip()[-300:]}")
dec, i, recs = json.JSONDecoder(), 0, []
while True:
    while i < len(txt) and txt[i].isspace(): i += 1
    if i >= len(txt): break
    try: o, i = dec.raw_decode(txt, i); recs.append(o)
    except Exception: nxt = txt.find("\n{", i); i = len(txt) if nxt < 0 else nxt + 1
if len(recs) < 0.98 * len(_nls):
    sys.exit(f"tally: SHORT READ {len(recs)} records vs {len(_nls)} objects in done/ -> not reporting")
by = {}
for j in recs:
    by[f"{j.get('scene')}__g{j.get('group')}"] = j
# screw audit (coordinator 2026-11-14): mech_runtime b6 lets a cracked screw free-spin out -> any pass whose executed
# ops include unscrew / screw_out / crack / twist on a screw is PROVISIONAL until re-run under a fixed runtime
SCREW = re.compile(r"unscrew|screw_out|screwout|screw(?!driver)|crack|twist", re.I)
def screw_nodes(j):
    out = []
    for n in j.get("nodes") or []:
        s = f"{n.get('tool','')} {n.get('node','')} {n.get('detail','')}"
        if n.get("ok") and SCREW.search(s):
            out.append(f"{n.get('node')}:{n.get('tool')}")
    if not out and SCREW.search(str(j.get("operation") or "")) and re.search(r"screw(?!driver)", str(j.get("operation")), re.I):
        out.append("operation:" + str(j.get("operation"))[:80])
    return out
prov = {k: screw_nodes(j) for k, j in by.items() if (j.get("pass_strict") or j.get("pass_relaxed"))}
prov = {k: v for k, v in prov.items() if v}
# level2_checks totals over every run's rows (latest record per scene group)
l2 = collections.Counter()
for j in by.values():
    rows = list(j.get("level2_checks") or [])     # run_gap's per-group total (shown if any run showed it)
    if not rows:
        for r in j.get("runs") or []:
            rows += r.get("level2_checks") or []
    for r in rows:
        l2["rows"] += 1
        if r.get("shown_strict"): l2["shown_strict"] += 1
        if r.get("pass") is False: l2["failed"] += 1
        if r.get("pass") is None: l2["unscored"] += 1
ps = sum(bool(j.get("pass_strict")) for j in by.values())
ps_prov = sum(bool(by[k].get("pass_strict")) for k in prov)
lab = collections.Counter(j.get("failure_label") for j in by.values() if not j.get("pass_strict"))
print(json.dumps({"done": len(by), "objects": len(recs), "pass_strict": ps, "pass_relaxed": sum(bool(j.get("pass_relaxed")) for j in by.values()),
                  "screw_provisional": {"any_pass": len(prov), "strict": ps_prov}, "pass_strict_nonprovisional": ps - ps_prov,
                  "level2_checks": dict(l2), "fail": lab.most_common(10)}))
if screw_out:
    with open(screw_out, "w") as f:
        f.write("scene_group\tpass_strict\tpass_relaxed\toperation\tscrew_ops\n")
        for k in sorted(prov):
            j = by[k]
            f.write(f"{k}\t{bool(j.get('pass_strict'))}\t{bool(j.get('pass_relaxed'))}\t{str(j.get('operation'))[:120]}\t{';'.join(prov[k])}\n")
for f in args:
    ids = [l.strip() for l in open(f) if l.strip()]
    d = [x for x in ids if x in by]
    print(f, "n", len(ids), "done", len(d), "strict", sum(bool(by[x].get("pass_strict")) for x in d))
    for x in ids:
        print("  ", x, ("S" if by[x].get("pass_strict") else "-") + " " + str(by[x].get("failure_label")) + (" PROVISIONAL-screw" if x in prov else "") if x in by else "pending")
# L2h 2026-11-14: the 25 b6 screw-provisional jobs (screw_provisional.tsv). Re-run under the new runtime once the l4b
# watcher moved their old done/ to backup/screw_b6/. Re-run failures labelled needs_tool are counted separately.
try:
    s25 = [l.split("\t")[0] for l in open("screw_provisional.tsv").read().splitlines()[1:] if l.strip()]
except OSError:
    s25 = []
if s25:
    bak = {u.rstrip("/").rsplit("/", 1)[-1] for u in subprocess.run(["gcloud", "storage", "ls", f"{Q}/backup/screw_b6/"],
           capture_output=True, text=True).stdout.split()}
    c = collections.Counter()
    for x in s25:
        j = by.get(x)
        if x not in bak: c["b6_provisional"] += 1
        elif j is None: c["rerun_pending"] += 1
        elif j.get("pass_strict"): c["rerun_strict"] += 1
        elif j.get("pass_relaxed"): c["rerun_relaxed"] += 1
        elif "needs_tool" in json.dumps(j): c["rerun_needs_tool"] += 1
        else: c["rerun_fail_other"] += 1
    print(json.dumps({"screw25": dict(c)}))
