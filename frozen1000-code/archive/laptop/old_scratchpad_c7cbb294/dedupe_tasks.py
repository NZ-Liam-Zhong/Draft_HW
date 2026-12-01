"""Tighter task de-duplication of the census: an episode is a new task when its action text (bag of content words,
cosine) is < SIM to every task already cut (segments_openaoe.json + segments_reka.json) and every one kept so far,
at most PER_REC episodes per long recording. Best-scoring episodes are considered first."""
import json, math, re, collections, sys
from pathlib import Path
S = Path(__file__).parent
SIM = float(sys.argv[1]) if len(sys.argv) > 1 else 0.35
PER_REC = int(sys.argv[2]) if len(sys.argv) > 2 else 3
STOP = set("""the a an of to and from with into onto on in at by for its it their his her person persons right left
hand hands both then again another other one two using use uses while also is are be being up down back over off out
small large white black blue green red yellow gray grey silver clear transparent table surface side top bottom part
parts piece pieces""".split())
def bag(texts):
    w = collections.Counter()
    for t in texts:
        for tok in re.findall(r"[a-z]+", t.lower()):
            tok = tok[:-1] if tok.endswith("s") and len(tok) > 4 else tok
            if tok not in STOP and len(tok) > 2: w[tok] += 1
    return w
def cos(a, b):
    num = sum(a[k] * b[k] for k in a if k in b)
    return num / (math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values())) or 1)
def strip(a): return re.sub(r"^\d+s ", "", a)
old = json.load(open(S / "segments_openaoe.json")) + json.load(open(S / "segments_reka.json"))
kept_bags = [bag([strip(a) for a in s["actions"]] + s.get("objects", [])) for s in old]
cand = sorted(json.load(open(S / "segments_openaoe_new.json")), key=lambda x: -x["score"])
used_t = {}
for s in old: used_t.setdefault(s["clip_id"], []).append((s["t0"], s["t1"]))
per = collections.Counter(s["clip_id"] for s in old)
out = []
for c in cand:
    if per[c["clip_id"]] >= PER_REC: continue
    if any(c["t0"] < t1 and t0 < c["t1"] for t0, t1 in used_t.get(c["clip_id"], [])): continue  # overlaps a cut
    b = bag([strip(a) for a in c["actions"]] + c["objects"])
    if not b or any(cos(b, k) >= SIM for k in kept_bags): continue
    kept_bags.append(b); out.append(c); per[c["clip_id"]] += 1
    used_t.setdefault(c["clip_id"], []).append((c["t0"], c["t1"]))
json.dump(out, open(S / f"segments_openaoe_tasks.json", "w"), indent=1, ensure_ascii=False)
print(f"sim<{SIM}, <= {PER_REC}/recording: {len(out)} new tasks from {len({c['clip_id'] for c in out})} recordings")
print(collections.Counter(c["family"] for c in out).most_common())
print(collections.Counter(c["material"] for c in out))
