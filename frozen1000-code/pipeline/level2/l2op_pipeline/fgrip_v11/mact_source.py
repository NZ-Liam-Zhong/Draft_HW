#!/usr/bin/env python3
"""Pick the RELEASED bundle + twin + Level 1 goal of a scene for mech_actuate (l2op, 2026-11-17 s270).

Why: gs to_gcp/doability/<sid>/{twin,isaac} can lag the NAS release (8e0ce819: clamp twin released ~13:00Z,
to_gcp still had the pre-clamp twin -> screws read DOESNT_HOLD). The tool must test exactly the released scene.

Rule (evaluator 2026-11-17T13:27Z):
  1. kit release: film_reexport/out/<sid>/ (LIVE marker + VERIFY.json) when VERIFY scene_usda_md5 == the NAS release md5;
     twin = VERIFY exporter_env FR_TWIN_URL (scene.py md5 must equal VERIFY twin_scene_py_md5),
     goal = VERIFY fr_l1_goal (md5 checked).
  2. otherwise to_gcp/doability/<sid>/ only if its isaac/scene.usda md5 == the NAS release md5;
     goal = from_gcp/doability_level1/<sid>/doability/goal.json.
  3. no match -> refuse (no test of an unreleased / stale scene).
The NAS release md5 (Usable L1_STATUS / RELEASE_LOG) is not readable from the VMs; it comes from
  --release-md5 <md5>, or a release index TSV (sid <TAB> released scene.usda md5 [...]; '#' comments; local path or gs URL)
  given by --release-index or env MACT_RELEASE_INDEX (default DEFAULT_INDEX below, published from the laptop side).
--allow-unverified (no release md5 known): kit if LIVE+ACCEPTED exist, else to_gcp; recorded verified=false.
Every choice is recorded (source kind, urls, md5s, verified, reason) and the downloaded scene.usda is re-hashed.
"""
import base64, hashlib, json, os, subprocess, time
from pathlib import Path

B = "gs://rss-frozen1000-sync"
DEFAULT_INDEX = f"{B}/scratch/coordinator/release_scene_md5.tsv"


def _run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def gs_cat(url):
    rc, o, _ = _run(["gcloud", "storage", "cat", url])
    return o if rc == 0 else None


def gs_md5(url):
    """hex md5 of a gs object from its metadata (None if missing / composite)."""
    rc, o, _ = _run(["gcloud", "storage", "objects", "describe", url, "--format=value(md5_hash)"])
    o = o.strip()
    if rc != 0 or not o:
        return None
    return base64.b64decode(o).hex()


def file_md5(p):
    h = hashlib.md5()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def parse_index(text, sid):
    """last row for sid wins (index is append-only, newest release last)."""
    md5 = None
    for ln in (text or "").splitlines():
        if not ln.strip() or ln.startswith("#"):
            continue
        f = ln.rstrip("\n").split("\t")
        if len(f) >= 2 and f[0] == sid and len(f[1]) == 32:
            md5 = f[1].lower()
    return md5


def release_md5(sid, given=None, index=None):
    if given:
        return given.lower(), "--release-md5"
    idx = index or os.environ.get("MACT_RELEASE_INDEX") or DEFAULT_INDEX
    text = gs_cat(idx) if idx.startswith("gs://") else (Path(idx).read_text() if Path(idx).exists() else None)
    if text is None:
        return None, f"release index {idx} not readable"
    m = parse_index(text, sid)
    return m, (f"index {idx}" if m else f"{sid} not in release index {idx}")


def kit_candidate(sid, cat=gs_cat, exists=lambda u: gs_md5(u) is not None):
    d = f"{B}/film_reexport/out/{sid}"
    live = cat(f"{d}/LIVE")
    if live is None:
        return None
    try:
        v = json.loads(cat(f"{d}/VERIFY.json") or "")
    except ValueError:
        return None
    env = v.get("exporter_env") or (v.get("export_settings") or {}).get("env") or {}
    tw, tw_how = env.get("FR_TWIN_URL"), "FR_TWIN_URL"
    if not tw and (v.get("kit") or {}).get("inputs"):
        tw, tw_how = v["kit"]["inputs"] + "/twin", "kit.inputs"
    if not tw and v.get("base_fixes_staged_dir"):  # s302: older VERIFY.json (base = fixes_staged staged_twin)
        tw, tw_how = f"{B}/fixes_staged/{v['base_fixes_staged_dir']}/staged_twin", "base_fixes_staged_dir"
        if not exists(tw + "/scene.py"):  # s325: staged_twin gone (superseded dir) -> to_gcp, sha256 checked
            tw = None
    # s365: staged_twin holds only the CHANGED twin files (scene.py, task.json); assets/ etc. come from the
    # to_gcp twin underneath (staged files overlaid on top; scene.py sha256 still checked after the overlay)
    tw_base = f"{B}/to_gcp/doability/{sid}/twin" if tw and tw_how == "base_fixes_staged_dir" else None
    if not tw:  # last resort: to_gcp twin, only accepted if scene.py sha256 == VERIFY base_twin_scene_sha256 (fetch checks)
        tw, tw_how = f"{B}/to_gcp/doability/{sid}/twin", "to_gcp (sha256 checked)"
    g = v.get("fr_l1_goal") or {}
    return {"kind": "kit_release", "bundle_url": f"{d}/isaac", "twin_url": tw, "twin_base_url": tw_base,
            "scene_usda_md5": (v.get("scene_usda_md5") or v.get("bundle_scene_usda_md5") or "").lower(),
            "twin_scene_py_md5": v.get("twin_scene_py_md5"), "twin_url_from": tw_how,
            "twin_scene_py_sha256": v.get("base_twin_scene_sha256"), "goal_url": g.get("path"), "goal_md5": g.get("md5"),
            "live_marker": live.strip()[:300], "accepted": bool(v.get("accepted")) and live.startswith("ACCEPTED"),
            "kit": (v.get("kit") or {}).get("md5"), "published_to_out_utc": v.get("published_to_out_utc")}


def togcp_candidate(sid, md5=gs_md5):
    d = f"{B}/to_gcp/doability/{sid}"
    m = md5(f"{d}/isaac/scene.usda")
    if m is None:
        return eval_candidate(sid, md5)
    return {"kind": "to_gcp", "bundle_url": f"{d}/isaac", "twin_url": f"{d}/twin", "scene_usda_md5": m,
            "twin_scene_py_md5": None, "goal_url": f"{B}/from_gcp/doability_level1/{sid}/doability/goal.json",
            "goal_md5": None}


def eval_candidate(sid, md5=gs_md5, cat=gs_cat):
    """s551: eval-package scenes (eval_1..4__*) are released FLAT: to_gcp/doability/<sid>/scene.usda (+ original/ sublayer
    usdz, deps/), no isaac/ or twin/ dir. Goal = the L1 requalify goal from_gcp/doability_level1/<sid>/doab/<goal>
    (result.json requalify.goal). md5 of scene.usda is still checked against the NAS release md5 by choose()."""
    d = f"{B}/to_gcp/doability/{sid}"
    m = md5(f"{d}/scene.usda")
    if m is None:
        return None
    L = f"{B}/from_gcp/doability_level1/{sid}"
    goal = None
    try:
        r = json.loads(cat(f"{L}/result.json") or "{}")
        goal = (r.get("requalify") or {}).get("goal")
    except Exception:
        goal = None
    return {"kind": "eval_package", "bundle_url": d, "twin_url": None, "scene_usda_md5": m,
            "twin_scene_py_md5": None, "goal_url": f"{L}/doab/{goal}" if goal else None, "goal_md5": None,
            "goal_note": None if goal else "no L1 requalify goal in from_gcp/doability_level1"}


def choose(sid, rel, kit, tg, allow_unverified=False):
    """pure decision (tested offline). returns (source dict or None, reason)."""
    if rel:
        if kit and kit["scene_usda_md5"] == rel:
            return dict(kit, release_md5=rel, verified=True), "kit release VERIFY usda md5 == NAS release md5"
        if tg and tg["scene_usda_md5"] == rel:
            return dict(tg, release_md5=rel, verified=True), "to_gcp scene.usda md5 == NAS release md5"
        return None, (f"REFUSED: no bucket copy matches the NAS release md5 {rel} (kit {kit and kit['scene_usda_md5']}, "
                      f"to_gcp {tg and tg['scene_usda_md5']}) -> release not synced yet")
    if not allow_unverified:
        return None, "REFUSED: NAS release md5 unknown (give --release-md5 / --release-index, or --allow-unverified)"
    if kit and kit.get("accepted"):
        return dict(kit, release_md5=None, verified=False), "UNVERIFIED: kit LIVE+ACCEPTED, NAS md5 unknown"
    if tg:
        return dict(tg, release_md5=None, verified=False), "UNVERIFIED: to_gcp, NAS md5 unknown"
    return None, "REFUSED: no bundle in film_reexport/out or to_gcp"


def fetch(src, sid, W):
    """download bundle/twin/goal into W/{src,twin_src,level1_goal.json}; verify md5s. returns list of problems."""
    bad = []
    sd, td = W / "src" / "isaac", W / "src" / "twin"
    jobs = [(src["bundle_url"], sd)]
    if src.get("twin_base_url"):  # s365: full twin first, then the staged (changed) files on top
        jobs.append((src["twin_base_url"], td))
    jobs.append((src["twin_url"], td))
    for url, dst in jobs:
        dst.mkdir(parents=True, exist_ok=True)
        if not url:  # s551 eval_package: no twin dir (doab_eval falls back to the bundle)
            continue
        for t in range(3):  # s302: Spot runners sometimes kill gcloud/gsutil (Terminated)
            if src.get("twin_base_url") and url == src["twin_url"]:  # s365 overlay: always overwrite
                rc, _, e = _run(["gcloud", "storage", "cp", "-r", url.rstrip("/") + "/*", str(dst) + "/"])
            else:
                rc, _, e = _run(["gcloud", "storage", "rsync", "-r", "-x", r".*\.mp4$", url, str(dst)])
            if rc == 0 or "Did not find existing container" in e:
                break
            time.sleep(15 * (t + 1))
        if rc != 0:
            bad.append(f"rsync {url}: {e[-200:]}")
    u = sd / "scene.usda"
    src["scene_usda_md5_local"] = file_md5(u) if u.exists() else None
    if src["scene_usda_md5_local"] != src["scene_usda_md5"]:
        bad.append(f"downloaded scene.usda md5 {src['scene_usda_md5_local']} != {src['scene_usda_md5']}")
    sp = td / "scene.py"
    src["twin_scene_py_md5_local"] = file_md5(sp) if sp.exists() else None
    if src.get("twin_scene_py_md5") and src["twin_scene_py_md5_local"] != src["twin_scene_py_md5"]:
        bad.append(f"twin scene.py md5 {src['twin_scene_py_md5_local']} != VERIFY {src['twin_scene_py_md5']}")
    if sp.exists() and src.get("twin_scene_py_sha256"):
        h = hashlib.sha256(sp.read_bytes()).hexdigest()
        src["twin_scene_py_sha256_local"] = h
        if h != src["twin_scene_py_sha256"]:
            bad.append(f"twin scene.py sha256 {h[:12]} != VERIFY base_twin_scene_sha256 {src['twin_scene_py_sha256'][:12]}")
    elif src.get("twin_url_from", "").startswith("to_gcp"):
        bad.append("twin from to_gcp but VERIFY has no base_twin_scene_sha256 -> cannot verify")
    g = W / "level1_goal.json"
    if src.get("goal_url"):
        _run(["gcloud", "storage", "cp", src["goal_url"], str(g)])
    src["goal_md5_local"] = file_md5(g) if g.exists() else None
    if src.get("goal_md5") and src["goal_md5_local"] != src["goal_md5"]:
        bad.append(f"goal md5 {src['goal_md5_local']} != VERIFY {src['goal_md5']}")
        g.unlink(missing_ok=True)
    return bad


def resolve(sid, W, release_md5_arg=None, index=None, allow_unverified=False):
    """returns (source dict, None) or (None, reason). Writes W/source.json; re-uses a fetched copy only if it matches."""
    W = Path(W)
    rel, rel_how = release_md5(sid, release_md5_arg, index)
    kit, tg = kit_candidate(sid), togcp_candidate(sid)
    src, why = choose(sid, rel, kit, tg, allow_unverified)
    if src is None:
        return None, f"{why} [{rel_how}]"
    src.update(sid=sid, reason=why, release_md5_from=rel_how)
    sj = W / "source.json"
    old = json.loads(sj.read_text()) if sj.exists() else {}
    u = W / "src" / "isaac" / "scene.usda"
    if not (old.get("bundle_url") == src["bundle_url"] and u.exists() and file_md5(u) == src["scene_usda_md5"]):
        import shutil
        for p in ("src", "twin", "level1_goal.json"):
            q = W / p
            shutil.rmtree(q, ignore_errors=True) if q.is_dir() else q.unlink(missing_ok=True)
        bad = fetch(src, sid, W)
        if bad:
            return None, "FAILED fetch: " + "; ".join(bad)
    else:
        src = dict(old, **{k: v for k, v in src.items() if not k.endswith("_local")})
    W.mkdir(parents=True, exist_ok=True)
    sj.write_text(json.dumps(src, indent=1))
    return src, None


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="show which released copy mech_actuate would test (no download)")
    ap.add_argument("sid"); ap.add_argument("--release-md5"); ap.add_argument("--release-index")
    ap.add_argument("--allow-unverified", action="store_true")
    a = ap.parse_args()
    rel, how = release_md5(a.sid, a.release_md5, a.release_index)
    s, why = choose(a.sid, rel, kit_candidate(a.sid), togcp_candidate(a.sid), a.allow_unverified)
    print(json.dumps({"release_md5": rel, "from": how, "reason": why, "source": s}, indent=1))
