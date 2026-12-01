"""paired_check.py <queue>: for each sid, is a fixer goal paired with the current film_reexport/out bundle?
paired = fixes_staged/<sid>/VERIFY.json names a scene_usda md5 equal to the current out/<sid>/isaac/scene.usda md5,
or its scene_bundle points at film_reexport/out/<sid>. Prints: sid  paired|free  detail"""
import hashlib, json, subprocess, sys
B = "gs://rss-frozen1000-sync"
def sh(*a): return subprocess.run(list(a), capture_output=True).stdout
for line in open(sys.argv[1]):
    s = line.split()[0]
    out = sh("gsutil", "cat", f"{B}/film_reexport/out/{s}/isaac/scene.usda")
    om = hashlib.md5(out).hexdigest() if out else None
    vj = sh("gsutil", "cat", f"{B}/fixes_staged/{s}/VERIFY.json")
    try: v = json.loads(vj) if vj else {}
    except Exception: v = {}
    t = json.dumps(v)
    gm = v.get("scene_usda_md5") or ""
    paired = bool(om) and ((gm and om.startswith(gm[:8])) or f"film_reexport/out/{s}" in t)
    print(f"{s}\t{'paired' if paired else 'free'}\tout={om[:8] if om else '-'} goal_md5={gm[:8] or '-'} staged={'y' if v else 'n'}", flush=True)
