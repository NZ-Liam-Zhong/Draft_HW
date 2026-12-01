"""fixer 7e: band pre-strain inertness check. Builds the twin ONCE (rss_isaac_export.__main__ flow, --settle as given),
then exports the same sim three times: live exporter -> OUT/old, band prototype -> OUT/new, live again -> OUT/old2.
old==old2 shows the export is repeatable; then old vs new isolates the prototype's change.
usage: python dual_export.py TWIN OUT [--settle N]"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "dualpkg2"))
twin, out = sys.argv[1], sys.argv[2]
settle = sys.argv[sys.argv.index("--settle") + 1] if "--settle" in sys.argv else "0"
import rss_isaac_export.__main__ as M
import rss_isaac_export_band.usd_export as BAND
live_export = M.export_sim
calls = []
def triple(sim, o, opts):
    res = None
    for tag, fn in (("old", live_export), ("new", BAND.export_sim), ("old2", live_export)):
        d = os.path.join(out, tag); os.makedirs(d, exist_ok=True)
        m = fn(sim, d, opts)
        calls.append((tag, m["counts"].get("rod_prestrained_joints", 0), m["counts"].get("rod_threaded_pairs_filtered", 0), m["counts"].get("rod_solid_overlap_pairs_kept", 0)))
        if tag == "old":
            res = m
    return res
M.export_sim = triple
rc = M.main([twin, "--out", os.path.join(out, "old"), "--settle", settle])
print("DUAL", json.dumps(calls), "rc", rc, flush=True)
