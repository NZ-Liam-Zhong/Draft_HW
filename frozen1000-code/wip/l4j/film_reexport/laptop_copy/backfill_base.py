"""backfill_base.py: add base_twin_scene_sha256 + base_fix to VERIFY.json of every ACCEPTED film output lacking them."""
import json, subprocess, hashlib, re
B = "gs://rss-frozen1000-sync"
def sh(*a, inp=None): return subprocess.run(list(a), capture_output=True, text=True, input=inp).stdout
acc = [l.split("/")[-2] for l in sh("gsutil", "ls", f"{B}/film_reexport/out/*/ACCEPTED").split()]
for s in acc:
    v = json.loads(sh("gsutil", "cat", f"{B}/film_reexport/out/{s}/VERIFY.json") or "{}")
    if not v or v.get("base_twin_scene_sha256"):
        continue
    staged = str(v.get("base", "")).startswith("fixed: fixes_staged")
    custom = str(v.get("base", "")).startswith("custom twin: ")
    twin = f"{B}/fixes_staged/{s}/staged_twin/scene.py" if staged else (str(v["base"])[len("custom twin: "):].strip() + "/scene.py" if custom else f"{B}/film_reexport/src/{s}/twin/scene.py")
    data = subprocess.run(["gsutil", "cat", twin], capture_output=True).stdout
    v["base_twin_scene_sha256"] = hashlib.sha256(data).hexdigest() if data else None
    if staged:
        p = sh("gsutil", "ls", "-l", f"{B}/fixes_staged/{s}/ACCEPTED").split()
        v["base_fix"] = p[1] if len(p) > 2 else "unknown"
    else:
        base = sh("gsutil", "cat", f"{B}/film_reexport/src/{s}/BASE")
        m = re.search(r"20\d\d-\d\d-\d\dT[0-9:]{8}[-+Z0-9:]*", base)
        v["base_fix"] = m.group(0) if m else "none"
    if staged and v.get("base_ts") is None and v["base_fix"] not in ("unknown",):
        v["base_ts"] = v["base_fix"]
    v["base_identity_backfilled"] = True
    sh("gsutil", "-q", "cp", "-", f"{B}/film_reexport/out/{s}/VERIFY.json", inp=json.dumps(v, indent=1))
    print(s, v["base_fix"], (v["base_twin_scene_sha256"] or "")[:12])
