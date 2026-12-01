#!/usr/bin/env python3
"""offline tests for mact_source.choose / parse_index / kit_candidate (no gs, no Isaac)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import mact_source as m
K = {"kind": "kit_release", "scene_usda_md5": "a" * 32, "accepted": True}
T = {"kind": "to_gcp", "scene_usda_md5": "b" * 32}
s, w = m.choose("x", "a" * 32, K, T); assert s["kind"] == "kit_release" and s["verified"], w
s, w = m.choose("x", "b" * 32, K, T); assert s["kind"] == "to_gcp" and s["verified"], w
s, w = m.choose("x", "c" * 32, K, T); assert s is None and w.startswith("REFUSED"), w          # release not synced
s, w = m.choose("x", "b" * 32, None, T); assert s["kind"] == "to_gcp"
s, w = m.choose("x", None, K, T); assert s is None and "unknown" in w                          # no NAS md5 -> refuse
s, w = m.choose("x", None, K, T, True); assert s["kind"] == "kit_release" and s["verified"] is False
s, w = m.choose("x", None, dict(K, accepted=False), T, True); assert s["kind"] == "to_gcp" and not s["verified"]
s, w = m.choose("x", None, None, None, True); assert s is None
idx = "# c\nx\t" + "1" * 32 + "\t2026\ny\t" + "2" * 32 + "\nx\t" + "3" * 32 + "\nbad\tshort\n"
assert m.parse_index(idx, "x") == "3" * 32 and m.parse_index(idx, "y") == "2" * 32 and m.parse_index(idx, "z") is None
V = {"scene_usda_md5": "A" * 32, "twin_scene_py_md5": "t", "accepted": True, "fr_l1_goal": {"path": "gs://g", "md5": "gm"},
     "exporter_env": {"FR_TWIN_URL": "gs://tw"}, "kit": {"md5": "k"}}
files = {"LIVE": "ACCEPTED FIX+FILM ...", "VERIFY.json": json.dumps(V)}
cat = lambda u: files.get(u.rsplit("/", 1)[1])
k = m.kit_candidate("x", cat)
assert k["scene_usda_md5"] == "a" * 32 and k["twin_url"] == "gs://tw" and k["goal_md5"] == "gm" and k["accepted"]
files["LIVE"] = "FLAKY FIX+FILM ..."; assert not m.kit_candidate("x", cat)["accepted"]
assert m.kit_candidate("x", lambda u: None) is None
V2 = {"scene_usda_md5": "a" * 32, "base_fixes_staged_dir": "d", "base_twin_scene_sha256": "h"}  # s325 staged_twin gone
files2 = {"LIVE": "ACCEPTED", "VERIFY.json": json.dumps(V2)}; cat2 = lambda u: files2.get(u.rsplit("/", 1)[1])
assert m.kit_candidate("x", cat2, lambda u: True)["twin_url_from"] == "base_fixes_staged_dir"
assert m.kit_candidate("x", cat2, lambda u: False)["twin_url"].endswith("/to_gcp/doability/x/twin")
print("test_source OK")
# s365: staged_twin (changed files only) is overlaid on the full to_gcp twin
_V2 = {"scene_usda_md5": "a" * 32, "accepted": True, "base_fixes_staged_dir": "D", "base_twin_scene_sha256": "s"}
_c = m.kit_candidate("sx", cat=lambda u: "ACCEPTED" if u.endswith("/LIVE") else json.dumps(_V2), exists=lambda u: True)
assert _c["twin_url"].endswith("/fixes_staged/D/staged_twin") and _c["twin_base_url"].endswith("/to_gcp/doability/sx/twin"), _c
_c = m.kit_candidate("sx", cat=lambda u: "ACCEPTED" if u.endswith("/LIVE") else json.dumps(_V2), exists=lambda u: False)
assert _c["twin_base_url"] is None and _c["twin_url"].endswith("/to_gcp/doability/sx/twin"), _c
print("test_source overlay OK")
