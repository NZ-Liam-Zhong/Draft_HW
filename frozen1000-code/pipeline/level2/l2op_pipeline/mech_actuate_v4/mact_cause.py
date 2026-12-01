#!/usr/bin/env python3
"""mact_cause.py: cause column for every non-WORKS mechanism in a mact_collect table.
usage: mact_cause.py <collect.tsv> <out.tsv> [--cache DIR]
cause = TOOL (the test cannot drive/see it), SCENE (twin/physics really fails), UNSURE; + one-line evidence + group.
Reads mech_actuate.json + verdicts.txt of each job from gs jobpool/out/l2op/<jobid>/ (cached)."""
import csv, json, os, re, subprocess, sys, collections
OUT = "gs://rss-frozen1000-sync/jobpool/out/l2op"
def fetch(jid, cache):
    j, v = f"{cache}/{jid}.json", f"{cache}/{jid}.v.txt"
    for src, dst in ((f"{OUT}/{jid}/mech_actuate.json", j), (f"{OUT}/{jid}/verdicts.txt", v)):
        if not os.path.exists(dst): subprocess.run(["gsutil", "-q", "cp", src, dst], check=False)
    d = json.load(open(j)) if os.path.exists(j) else {"states": {}}
    why = {}
    if os.path.exists(v):
        for l in open(v):
            f = l.rstrip("\n").split("\t")
            if len(f) >= 9: why[(f[1], f[3])] = f[8]
    return d, why
def state_ev(m, w):
    bad = [p for p in m.get("phases", []) if p.get("ok") is False]
    p = bad[0] if bad else {}
    ev = [e.get("event") for e in ((p.get("runtime") or {}).get("events") or [])]
    short = re.search(r"stopped ([\d.]+)-([\d.]+) mm short", w or "")
    return dict(v=m.get("verdict"), phase=p.get("phase"), t=p.get("t"), dp=p.get("dp_max_mm"), ev=ev, why=w or m.get("why") or "",
                short=float(short.group(2)) if short else None, bf=m.get("break_force_n"), ct=m.get("crack_torque_nm"))
def classify(typ, comb, st):
    """st: {state: ev}; returns cause, group, evidence (decided on the state that gave the combined verdict)."""
    s = next((x for x in st.values() if x["v"] == comb), None) or next(iter(st.values()), None)
    if s is None: return "TOOL", "budget", "no per-state result (not run)" if comb == "NOT_RUN" else "no per-state result"
    w, ph = s["why"], s["phase"] or ""
    if comb == "NOT_RUN" or s["v"] == "NOT_RUN" or "budget used" in w: return "TOOL", "budget", w[:100] or "not run (budget)"
    if "AttributeError" in w or "Error" in w.split(":")[0]: return "TOOL", "tool_error", w[:100]
    if "driven by its button" in w: return "TOOL", "latch_via_button", "latch has no own actuation point; tested through its button"
    if "no bodies + rel_pose" in w: return "TOOL", "plug_no_rigid_pair", "manifest plug has no bodies/rel_pose (cable plug): test cannot drive it"
    if "starts loose" in w: return "TOOL", "screw_loose_contact_column", "screw starts loose: needs placing on the axis (contact column, not built)"
    if comb == "NO_CHANGE" and s["short"] is not None:
        if s["short"] > 60: return "TOOL", "servo_prepose_far", f"servo stopped {s['short']:.0f} mm short of the 2 cm pre-pose (pre-pose target wrong)"
        if typ == "seal": return "SCENE", "seal_never_arms", f"seal starts open, strips held (moved 0 mm, {s['short']:.0f} mm short), runtime never arms (GX011128 pattern: export)"
        return "UNSURE", "servo_part_held", f"part did not move at all toward pre-pose ({s['short']:.0f} mm short at cap): anchored in scene or servo cannot push"
    if comb == "NO_CHANGE" and "travel < depth" in w: return "UNSURE", "button_short_travel", w[:100]
    if comb == "NO_CHANGE" and ph == "open": return "UNSURE", "snap_wont_open_2x", f"did not open at 2x break force {s['bf']} N (pull direction?)"
    if comb == "NO_CHANGE" and ph in ("crack", "seat"): return "UNSURE", f"screw_{ph}_fail", f"screw {ph} not reached (crack torque {s['ct']} N m)"
    if comb == "BREAKS" and ph == "hold_joined_gravity":
        return "SCENE", "breaks_at_load", f"lets go under gravity alone at t={s['t']} s (dp {s['dp']} mm): mated pose vs joint rel_pose mismatch"
    if comb == "BREAKS" and ph.startswith("hold_") and "0.5x" in ph:
        return "SCENE", f"{typ}_breaks_below_half", f"opens at 0.5x of twin break force {s['bf']} N (t={s['t']} s, creep {s['dp']} mm) = runtime joint weaker than twin"
    if comb == "BREAKS" and "below 0.5x" in w: return "SCENE", f"{typ}_breaks_below_half", w[:100]
    if comb == "DOESNT_HOLD" and typ == "screw" and ph == "unthread":
        return "SCENE", "screw_threaded_loose", "threaded screw backs out/reframes in the hold (no Coulomb clamp) -> re-run on 8135c8"
    if comb == "DOESNT_HOLD" and ph == "hold_free" and "form" in s["ev"]:
        return "UNSURE", "freed_part_resnaps", "freed part re-snaps in the free hold (routine carry vs real re-form)"
    return "UNSURE", "other", f"{s['v']} phase {ph} {w[:80]}"
def main():
    a = sys.argv[1:]; cache = "/tmp/mact_cause_cache"
    if "--cache" in a: i = a.index("--cache"); cache = a[i + 1]; del a[i:i + 2]
    os.makedirs(cache, exist_ok=True)
    rows = [r for r in csv.DictReader(open(a[0]), delimiter="\t") if r["combined"] != "WORKS"]
    out = []; jobs = {}
    for r in rows:
        if r["jobid"] not in jobs: jobs[r["jobid"]] = fetch(r["jobid"], cache)
        d, why = jobs[r["jobid"]]
        st = {}
        for s in ("start", "goal"):
            m = (d["states"].get(s) or {}).get("mechanisms", {}).get(r["mechanism"])
            if m: st[s] = state_ev(m, why.get((r["mechanism"], s)))
        c, g, e = classify(r["type"], r["combined"], st)
        out.append([r["toolkit"], r["sid"], r["mechanism"], r["type"], r["combined"], c, g, e, r["jobid"]])
    with open(a[1], "w") as o:
        o.write("toolkit\tsid\tmechanism\ttype\tcombined\tcause\tgroup\tevidence\tjobid\n")
        for x in out: o.write("\t".join(map(str, x)) + "\n")
    c = collections.Counter(x[5] for x in out); print("cause:", dict(c))
    g = collections.defaultdict(list)
    for x in out: g[(x[5], x[6])].append(x)
    for (cs, gr), xs in sorted(g.items(), key=lambda k: (k[0][0], -len(k[1]))):
        sc = sorted({x[1].split("__")[0] + "__" + x[1].split("__")[1][:12] for x in xs})
        print(f"{cs:6} {gr:28} {len(xs):3} mech {len(sc):2} sc  e.g. {xs[0][7][:90]} | {', '.join(sc[:6])}{' ...' if len(sc) > 6 else ''}")
if __name__ == "__main__": main()
