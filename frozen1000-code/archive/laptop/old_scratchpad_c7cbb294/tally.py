import json, glob, os, collections
tot = collections.Counter(); ok = collections.Counter(); retried = collections.Counter()
for st in glob.glob(os.path.expanduser("~/rss/results/*/status.json")):
    s = json.load(open(st)); i = s.get("isaac") or {}
    if not i: m = "no_export"
    m = s.get("material") or (s.get("job") or {}).get("material") or "?"
    p = i.get("isaac_check_ok") is True and i.get("grain_check_ok") is not False
    tot[m] += 1; ok[m] += p
    if len(s.get("attempts") or []) > 1: retried["n"] += 1; retried["pass"] += p
T = sum(tot.values()); P = sum(ok.values())
print(f"finished {T}, pass {P} = {100*P/T:.1f}%")
for m in tot: print(f"  {m}: {ok[m]}/{tot[m]} ({100*ok[m]/tot[m]:.0f}%)")
print(f"went through retry ladder: {retried['n']}, pass after: {retried['pass']}")
