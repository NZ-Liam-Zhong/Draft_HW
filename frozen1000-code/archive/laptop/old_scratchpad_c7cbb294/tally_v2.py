import re, collections
S = "/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/"
ids = set(l.strip() for l in open(S + "retro_v2_ids.txt") if l.strip())
last = {}
for l in open(S + "pull_retrofits_gem.log"):
    if l[:5] < "00:17" and "review" not in l: continue  # v2 started 00:17 laptop time
    for s in ids:
        if s in l:
            if "DELIVERED" in l: last[s] = "delivered"
            elif "no change, reviewed" in l: last[s] = "no-change (reviewed)"
            elif "FAILED" in l and last.get(s) not in ("delivered", "no-change (reviewed)"): last[s] = "failed"
print(collections.Counter(last.values()), len(last), "of", len(ids))
