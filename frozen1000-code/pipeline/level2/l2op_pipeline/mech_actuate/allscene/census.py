import sys, json, base64, collections
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, sys.argv[1]); import mact_source as ms
W = sys.argv[2]
rel = {}
for ln in open(f"{W}/rel.tsv"):
    f = ln.rstrip("\n").split("\t")
    if len(f) >= 2 and len(f[1]) == 32: rel[f[0]] = f[1].lower()
tg = {}
for ln in open(f"{W}/tg.txt"):
    p = ln.split()
    if len(p) < 2: continue
    n, h = p
    tg[n.split("/")[2]] = base64.b64decode(h).hex()
kits = {l.strip().split("/")[-2] for l in open(f"{W}/kitv.txt") if l.strip()}
def one(sid):
    try:
        kit = ms.kit_candidate(sid) if sid in kits else None
        t = None
        if sid in tg:
            t = ms.togcp_candidate(sid, md5=lambda u: tg[sid])
        src, why = ms.choose(sid, rel[sid], kit, t)
        if not src: return sid, None, why, None
        m = ms.gs_cat(src["bundle_url"] + "/manifest.json")
        if m is None: return sid, src["kind"], "no manifest", None
        mechs = json.loads(m).get("mechanisms") or []
        return sid, src["kind"], why, [d.get("type") or d.get("kind") for d in mechs]
    except Exception as e:
        return sid, None, f"error {e!r}", None
with ThreadPoolExecutor(16) as ex:
    rows = list(ex.map(one, sorted(rel)))
with open(f"{W}/census.tsv", "w") as o:
    o.write("sid\trelease_md5\tsource\tn_mech\ttypes\tnote\n")
    for sid, k, why, ty in rows:
        o.write(f"{sid}\t{rel[sid]}\t{k or '-'}\t{'' if ty is None else len(ty)}\t{','.join(map(str,ty or []))}\t{why}\n")
c = collections.Counter(); tc = collections.Counter(); sc = collections.Counter()
for sid, k, why, ty in rows:
    c["refused" if k is None else ("nomanifest" if ty is None else ("mech" if ty else "nomech"))] += 1
    if ty:
        tc.update(ty); sc.update(set(ty)); c["src_" + k] += 1
print(dict(c)); print("mechs", dict(tc)); print("scenes", dict(sc))
