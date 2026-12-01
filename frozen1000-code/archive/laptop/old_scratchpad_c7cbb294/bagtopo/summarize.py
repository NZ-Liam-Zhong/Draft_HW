import json, re
from collections import Counter, defaultdict
rows = [json.loads(l) for l in open("topo.jsonl") if l.startswith("{")]
BAG = re.compile(r"bag|pouch|sleeve|mailer|packet|envelope|wrap|sack|liner|parcel|case_film|film", re.I)
bag = [r for r in rows if "sheet" in r and BAG.search(r["sheet"])]
other = [r for r in rows if "sheet" in r and not BAG.search(r["sheet"])]
err = [r for r in rows if "error" in r]
print(len(rows), "sheets;", len(bag), "bag-like by name;", len(other), "other;", len(err), "scenes unreadable")
print("bag-like classes:", Counter(r["class"] for r in bag))
print("other classes:", Counter(r["class"] for r in other))
g = lambda r, k: (r.get(k) or [None, None, None])[1]
import statistics as st
for lab in ("rest_interior", "rest_mouth", "state_interior", "state_mouth"):
    v = [g(r, f"gap_mm_{lab}") for r in bag if g(r, f"gap_mm_{lab}") is not None]
    print(f"  median layer gap {lab}: over sheets min {min(v):.2f} median {st.median(v):.2f} max {max(v):.2f} mm (n={len(v)})")
print("  nonmanifold edges >0:", sum(1 for r in bag if r["nonmanifold_edges"]), " two-component sheets:", sum(1 for r in bag if r["components"] >= 2))
by = defaultdict(list)
for r in bag: by[r["scene"]].append(r)
with open("bag_topology_film_into.tsv", "w") as f:
    f.write("scene\tsheet\tclass\tcomponents\tboundary_loops\tgap_rest_interior_mm(min/med/p90)\tgap_rest_mouth_mm\tgap_state_interior_mm\tgap_state_mouth_mm\trest_extent_mm\n")
    for r in bag:
        f.write("\t".join(str(x) for x in (r["scene"], r["sheet"], r["class"], r["components"], r["boundary_loops"], r.get("gap_mm_rest_interior"), r.get("gap_mm_rest_mouth"), r.get("gap_mm_state_interior"), r.get("gap_mm_state_mouth"), r["rest_extent_mm"])) + "\n")
print("scenes with bag-like sheets:", len(by))
for s, rs in sorted(by.items()):
    c = Counter(r["class"] for r in rs)
    gi = sorted(g(r, "gap_mm_rest_interior") or 0 for r in rs); gs = sorted(g(r, "gap_mm_state_interior") or 0 for r in rs)
    print(f"{s[:44]:44s} {len(rs):2d} {dict(c)} rest_gap_med {gi[len(gi)//2]:.1f} state_gap_med {gs[len(gs)//2]:.1f}")
