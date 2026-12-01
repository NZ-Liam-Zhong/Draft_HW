import json, subprocess, hashlib, sys
B = "gs://rss-frozen1000-sync"
def sh(*a, inp=None): return subprocess.run(list(a), capture_output=True, text=True, input=inp)
for s in sys.argv[1:]:
    vs = sh("gsutil", "cat", f"{B}/film_reexport/out/{s}/VERIFY.json").stdout
    open(f"{s}.VERIFY.json.bak", "w").write(vs); v = json.loads(vs)
    acc = sh("gsutil", "-q", "stat", f"{B}/film_reexport/out/{s}/ACCEPTED").returncode == 0
    staged_scene = subprocess.run(["gsutil", "cat", f"{B}/fixes_staged/{s}/staged_twin/scene.py"], capture_output=True).stdout
    src_scene = subprocess.run(["gsutil", "cat", f"{B}/film_reexport/src/{s}/twin/scene.py"], capture_output=True).stdout
    srcts = sh("gsutil", "ls", "-l", f"{B}/film_reexport/src/{s}/twin/scene.py").stdout.split()[1]
    stg = sh("gsutil", "ls", "-l", f"{B}/fixes_staged/{s}/ACCEPTED").stdout.split()[1]
    if staged_scene and hashlib.sha256(staged_scene).digest() != hashlib.sha256(src_scene).digest():
        print(s, "STAGED TWIN DIFFERS FROM SRC -> needs re-verify, not touched"); continue
    assert src_scene and srcts < v["verified_utc"] and stg < v["verified_utc"] + ":99", (s, srcts, stg, v["verified_utc"])
    v["base_twin_scene_sha256"] = hashlib.sha256(src_scene).hexdigest()
    v.setdefault("base_fix", stg); v["base_fix"] = v["base_fix"] or stg
    v["base_ts"] = v.get("base_ts") or stg
    v["base_twin_note"] = ("fix is goal-only (staged_twin has no scene.py)" if not staged_scene else "staged_twin scene.py identical to src twin") + \
        "; exported twin = film_reexport/src twin (scene.py " + srcts + "), sha added 2026-11-14 by film agent, no re-export needed"
    r = sh("gsutil", "-q", "cp", "-", f"{B}/film_reexport/out/{s}/VERIFY.json", inp=json.dumps(v, indent=1))
    print(s, "ACCEPTED" if acc else "NO-ACCEPTED-MARKER", v["base_twin_scene_sha256"][:16], "base_fix", v["base_fix"], "verified", v["verified_utc"], "cp_rc", r.returncode)
