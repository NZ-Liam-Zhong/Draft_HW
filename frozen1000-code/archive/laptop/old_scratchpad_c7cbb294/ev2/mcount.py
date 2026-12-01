import csv, collections
ids = list(dict.fromkeys(l.strip() for l in open("/tmp/m_inject_ids.txt") if l.strip()))
rows = collections.defaultdict(list)
for r in csv.DictReader(open("/home/test/Desktop/doability_l1_rerun_20261113_results.csv")):
    rows[r["scene"]].append(r)
st = collections.Counter(); det = []
for s in ids:
    m = [r for r in rows.get(s, []) if "Release M" in (r.get("rerun_reason") or "")]
    if not m:
        st["not_finished"] += 1; det.append((s, "-", "-", "-")); continue
    r = m[-1]; v = r["verdict"]; old = r.get("old_verdict", "")
    if not r.get("finished"):
        st["not_finished"] += 1
    elif v.upper().startswith("INFRA") or r.get("toolkit_suspect") not in ("", "0", None):
        st["infra_fail"] += 1
    else:
        nv = "VALID" if v in ("VALID", "GOAL VALID") else "NOT_VALID"
        no = "VALID" if old in ("VALID", "GOAL VALID") else "NOT_VALID"
        st[("unchanged_" if nv == no else "flip_to_") + nv] += 1
    det.append((s, old, v, r.get("finished")))
print(dict(st))
for d in det: print(*d, sep="\t")
