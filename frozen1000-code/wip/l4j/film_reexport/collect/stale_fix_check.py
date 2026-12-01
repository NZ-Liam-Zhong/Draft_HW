"""stale_fix_check.py (run by collect.sh each cycle): film outputs whose base predates the scene's newest
fixes_staged ACCEPTED. For each: drop ACCEPTED + write HOLD (if accepted), delete status.json so the worker
re-exports it from the new fixed twin. Prints one line per action; flags ones the NAS release log shows released."""
import json, subprocess, datetime as dt, os
B = "gs://rss-frozen1000-sync"
def sh(*a): return subprocess.run(list(a), capture_output=True, text=True).stdout
def ts(x):
    try: return dt.datetime.fromisoformat(x.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
    except Exception: return None
fix = {}
for line in sh("gsutil", "ls", "-l", f"{B}/fixes_staged/*/ACCEPTED").splitlines():
    p = line.split()
    if len(p) == 3 and p[2].startswith("gs://"): fix[p[2].split("/")[-2]] = p[1]
outs = {l.split("/")[-2] for l in sh("gsutil", "ls", f"{B}/film_reexport/out/*/VERIFY.json").split()}
rel = {}
log = "/mnt/nas/Finished_Scenes/Usable_Scenes_1278/RELEASE_LOG.tsv"
if os.path.exists(log):
    for r in open(log).read().splitlines()[1:]:
        c = r.split("\t")
        if len(c) > 2: rel.setdefault(c[1], []).append((c[0], c[2]))
for s in sorted(outs & set(fix)):
    try: v = json.loads(sh("gsutil", "cat", f"{B}/film_reexport/out/{s}/VERIFY.json"))
    except Exception: continue
    base_ts = v.get("base_ts")
    if not base_ts and v.get("base", "").startswith("fixed: fixes_staged"):
        base_ts = v.get("verified_utc")  # older VERIFY: base fetched at most at verify time
    f_ts = ts(fix[s]); b_ts = ts(base_ts) if base_ts else None
    stale = f_ts is not None and (b_ts is None or f_ts > b_ts)
    if stale and not subprocess.run(["gsutil", "-q", "stat", f"{B}/fixes_staged/{s}/staged_twin/scene.py"]).returncode == 0:
        stale = False  # a fix without a staged twin (goal / task only) does not change what the film export is built from
    if stale and v.get("base_twin_scene_sha256"):
        # same twin as the newly staged fix (a fixer staged the very twin this film export was built from) -> not stale
        import hashlib
        staged = subprocess.run(["gsutil", "cat", f"{B}/fixes_staged/{s}/staged_twin/scene.py"], capture_output=True).stdout
        if staged and hashlib.sha256(staged).hexdigest() == v["base_twin_scene_sha256"]:
            stale = False
    if not stale: continue
    # coordinator 2026-11-14: never auto-replace an ACCEPTED out/ bundle (a fixer's goal may be paired with it); report only
    print(f"STALE-CANDIDATE {s} base={base_ts or 'original'} fix={fix[s]} -- not re-queued (needs the goal's fixer to agree)")
    continue
    accepted = bool(sh("gsutil", "ls", f"{B}/film_reexport/out/{s}/ACCEPTED").strip())
    released_film = [r for r in rel.get(s, []) if "FILM" in r[1].upper() or "film" in r[1]]
    if accepted:
        subprocess.run(["gsutil", "-q", "rm", f"{B}/film_reexport/out/{s}/ACCEPTED"])
        subprocess.run(["gsutil", "-q", "cp", "-", f"{B}/film_reexport/out/{s}/HOLD"],
                       input=f"stale base: fix accepted {fix[s]} after film base {base_ts or 'original'}; re-export queued\n", text=True)
    subprocess.run(["gsutil", "-q", "rm", f"{B}/film_reexport/out/{s}/status.json"])
    subprocess.run(["gsutil", "-q", "rm", f"{B}/film_reexport/claims/{s}"])  # free the claim so a fleet worker re-exports it
    print(f"STALE {s} base={base_ts or 'original'} fix={fix[s]} accepted_was={accepted}"
          + (f" ALREADY-RELEASED-FILM {released_film}" if released_film else "") + " -> HOLD/requeue")
