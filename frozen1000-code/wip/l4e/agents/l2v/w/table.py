import json, glob, os, sys
W = os.path.expanduser("~/rss/agents/l2v/w")
rows = {}
for d in sorted(glob.glob(f"{W}/jobs/*")):
    arm, sg = os.path.basename(d).split("_", 1)
    r = {}
    for p in glob.glob(f"{d}/root/*/result.json"):
        r = json.load(open(p))
    ro = open(f"{d}/run.out").read() if os.path.exists(f"{d}/run.out") else ""
    det = str(r.get("detail") or "")
    for n in r.get("nodes") or []:
        pass
    rows.setdefault(sg, {})[arm] = (("DONE" if "JOBDONE" in ro else "running"), r.get("pass_strict"), r.get("failure_label"),
                                    det[:160].replace("|", "/"), sum((x.get("wall_s") or 0) for x in r.get("runs", [])))
print("| scene__group | base d8057606 strict / label | fix 90a24824 strict / label | change | fix detail |")
print("|---|---|---|---|---|")
for sg, a in rows.items():
    b, f = a.get("base", ("-",) * 5), a.get("fix", ("-",) * 5)
    ch = "same" if (b[1], b[2]) == (f[1], f[2]) else ("BETTER" if f[1] and not b[1] else ("WORSE" if b[1] and not f[1] else "label change"))
    print(f"| {sg} | {b[0]} {b[1]} / {b[2]} | {f[0]} {f[1]} / {f[2]} | {ch} | {f[3]} |")
