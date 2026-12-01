# tally.py: pass counts of level2gap done/ with ONE gcloud cat (all objects streamed), + status of requeued id lists
import json, subprocess, sys, collections
Q = "gs://rss-frozen1000-sync/level2gap"
txt = subprocess.run(["nice", "-n", "15", "gcloud", "storage", "cat", f"{Q}/done/*"], capture_output=True, text=True).stdout
dec, i, recs = json.JSONDecoder(), 0, []
while True:
    while i < len(txt) and txt[i].isspace(): i += 1
    if i >= len(txt): break
    try: o, i = dec.raw_decode(txt, i); recs.append(o)
    except Exception: nxt = txt.find("\n{", i); i = len(txt) if nxt < 0 else nxt + 1
by = {}
for j in recs:
    by[f"{j.get('scene')}__g{j.get('group')}"] = j
ps = sum(bool(j.get("pass_strict")) for j in by.values())
lab = collections.Counter(j.get("failure_label") for j in by.values() if not j.get("pass_strict"))
print(json.dumps({"done": len(by), "objects": len(recs), "pass_strict": ps,
                  "pass_relaxed": sum(bool(j.get("pass_relaxed")) for j in by.values()), "fail": lab.most_common(10)}))
for f in sys.argv[1:]:
    ids = [l.strip() for l in open(f) if l.strip()]
    d = [x for x in ids if x in by]
    print(f, "n", len(ids), "done", len(d), "strict", sum(bool(by[x].get("pass_strict")) for x in d))
    for x in ids:
        print("  ", x, ("S" if by[x].get("pass_strict") else "-") + " " + str(by[x].get("failure_label")) if x in by else "pending")
