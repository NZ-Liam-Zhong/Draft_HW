"""Zero-margin region floors (2026-11-12, rss-fix-l4h): lower a containment region's z floor by 2 mm where it
coincides with the support the object rests on (static scan zero_margin_region; plan in zm_plan.json).

    python3 zm_run.py stage            # pull/copy shipped, stage, edit -> per scene ~/rss/fixes/<sid>/{shipped,staged,ZM_EDITS.json}
    python3 zm_run.py verify SID...    # measure_start before/after, replay the saved Level 1 goal; DIFF/VERIFY/FIX; publish

Edits only the floor number (z_range lower bound) of the named region: scene.py RegionSpec(name='<region>', ...) or,
when no such RegionSpec exists, an inline box in a task.json containment check of that object. Nothing else.
Regions are not part of the Isaac export (twin_info reads them from scene.py), so the shipped bundle is kept."""
import json, os, re, shutil, subprocess, sys
from pathlib import Path

FX = Path.home() / "rss" / "fixes"; PLAN = json.loads((FX / "zm_plan.json").read_text())
SKIP = {"caryx__EM1-0405", "egoinfinity__GX011133_b4e4e51e327b"}  # EM1-0405 dropped; GX011133 has an accepted fix (addendum done by hand)
B = "gs://rss-frozen1000-sync"
TOL = 6e-4; DROP = 0.002


def fmt(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return s.replace("0.", ".", 1) if s.startswith("0.") else (s.replace("-0.", "-.", 1) if s.startswith("-0.") else s)


def edit_scene(text, region, z_lo):
    for m in re.finditer(r"RegionSpec\(", text):
        i = m.end(); depth = 1; j = i
        while depth and j < len(text):
            depth += {"(": 1, ")": -1}.get(text[j], 0); j += 1
        call = text[i:j]
        if not re.search(r"name\s*=\s*['\"]" + re.escape(region) + r"['\"]", call):
            continue
        zm = re.search(r"z_range\s*=\s*\(\s*([-+\d.eE]+)\s*,", call)
        if not zm:
            return text, f"RegionSpec {region}: no z_range"
        a = float(zm.group(1))
        if abs(a - z_lo) > TOL:
            return text, f"RegionSpec {region}: floor {a} != scan z_lo {z_lo} (not edited)"
        new = call[:zm.start(1)] + fmt(a - DROP) + call[zm.end(1):]
        return text[:i] + new + text[j:], f"scene.py RegionSpec {region}: z floor {zm.group(1)} -> {fmt(a - DROP)}"
    return None, None


def edit_task(text, obj, z_lo):
    t = json.loads(text); hits = 0; out = text
    for c in t["success"]["checks"]:
        b = c.get("args", {}).get("b")
        if c.get("measure") == "containment" and c["args"].get("a") == obj and isinstance(b, dict) and \
                abs(float(b.get("z_range", [9])[0]) - z_lo) <= TOL:
            hits += 1
    if not hits:
        return None, None
    # text-level: the first number after each matching "z_range": [ within this object's containment checks
    parts = re.split(r'(?=\{\s*"measure"\s*:\s*"containment")', out); res = []
    for p in parts:
        if re.search(r'"a"\s*:\s*"' + re.escape(obj) + '"', p):
            def rep(m):
                v = float(m.group(2))
                return m.group(1) + (repr(round(v - DROP, 6)) if abs(v - z_lo) <= TOL else m.group(2))
            p = re.sub(r'("z_range"\s*:\s*\[\s*)([-+\d.eE]+)', rep, p, count=1)
        res.append(p)
    new = "".join(res); json.loads(new)
    return new, f"task.json inline box for {obj}: z floor {z_lo} -> {round(z_lo - DROP, 6)} ({hits} check(s))"


def stage():
    for sid, v in PLAN.items():
        if sid in SKIP or not v["edits"]:
            continue
        d = FX / sid
        if not (d / "shipped").exists():
            nas = FX / "zm" / "_nas" / sid
            if nas.exists():
                (d / "shipped").mkdir(parents=True)
                for x in ("twin", "isaac", "status.json"):
                    if (nas / x).exists():
                        (shutil.copytree if (nas / x).is_dir() else shutil.copy)(nas / x, d / "shipped" / x)
            else:
                r = subprocess.run(["gcloud", "storage", "rsync", "-r", "-q", f"{B}/to_gcp/doability/{sid}", str(d / "shipped")], capture_output=True)
                if not (d / "shipped" / "twin").exists():
                    print(sid, "NOT AVAILABLE yet"); shutil.rmtree(d, ignore_errors=True); continue
        g = d / "l1_goal.json"
        if not g.exists():
            subprocess.run(["gcloud", "storage", "cp", "-q", f"{B}/from_gcp/doability_level1/{sid}/doability/goal.json", str(g)], capture_output=True)
        subprocess.run(["python3", str(FX / "fixv.py"), "stage", sid], check=True)
        sc = d / "staged" / "twin" / "scene.py"; tk = d / "staged" / "twin" / "task.json"
        log = []
        for e in v["edits"]:
            s, msg = edit_scene(sc.read_text(), e["region"], e["z_lo"])
            if s is not None:
                if s != sc.read_text():
                    sc.write_text(s)
                log.append(msg); continue
            s, msg = edit_task(tk.read_text(), e["obj"], e["z_lo"])
            if s is not None:
                tk.write_text(s); log.append(msg); continue
            log.append(f"{e['region']} for {e['obj']}: not found in scene.py RegionSpecs or task.json inline boxes (no edit)")
        (d / "ZM_EDITS.json").write_text(json.dumps({"plan": v, "applied": log}, indent=1))
        print(sid, "|", " ; ".join(log), flush=True)


def verify(sid):
    d = FX / sid; g = d / "l1_goal.json"
    goal = ["--goal", str(g)] if g.exists() else []
    if not (d / "before" / "start" / "measure_start.json").exists():
        subprocess.run(["python3", str(FX / "fixv.py"), "run", sid, "before", *goal], capture_output=True)
    subprocess.run(["python3", str(FX / "fixv.py"), "run", sid, "after", *goal], capture_output=True)
    subprocess.run(["python3", str(FX / "fixv.py"), "report", sid], capture_output=True)
    v = json.loads((d / "VERIFY.json").read_text()); ed = json.loads((d / "ZM_EDITS.json").read_text())
    a, b = v["after"], v["before"]
    l1a, l1b = a.get("level1"), b.get("level1")
    start_ok = (a.get("measure_start") or {}).get("start_agreement")
    if not any("->" in x for x in ed["applied"]):
        verdict = "NO_EDIT"
    elif start_ok and (l1a is None or l1a.get("pass") or (l1b and not l1b.get("pass") and l1a.get("checks", "0/0").split("/")[0] >= l1b.get("checks", "0/0").split("/")[0])):
        verdict = "PASS" if (l1a is None or l1a.get("pass")) else "PASS_START (L1 not worse; goal still fails for other checks)"
    else:
        verdict = "FAIL"
    v["verdict"] = verdict; v["edits"] = ed["applied"]; v["re_export"] = "not needed: regions are read from scene.py by the evaluator, not exported"
    (d / "VERIFY.json").write_text(json.dumps(v, indent=1))
    l1s = "no saved Level 1 goal" if l1a is None else f"saved Level 1 goal {l1b.get('checks') if l1b else '?'} -> {l1a.get('checks')}{' (GOAL VALID)' if l1a.get('pass') else ''}"
    (d / "FIX.md").write_text(
        "Zero-margin region floor (batch, 2026-11-12): " + "; ".join(ed["applied"]) +
        ". The floor sat exactly where the object's origin rests on its support, so containment was decided by rounding; "
        f"it is now 2 mm lower, nothing else changed (no re-export: regions are not in the bundle). "
        f"measure_start start agreement: {start_ok}; {l1s}.\n")
    subprocess.run([str(FX / "publish.sh"), sid] + ([str(g)] if g.exists() else []), capture_output=True)
    print(sid, verdict, l1s, flush=True)
    return verdict


if __name__ == "__main__":
    if sys.argv[1] == "stage":
        stage()
    else:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(verify, sys.argv[2:]))
