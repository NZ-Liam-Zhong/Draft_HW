"""On rss-fix-l4k. For each finished rebuild: summarise (Isaac gates, task.json mechanism checks, Claude cost),
optionally push it to to_gcp/doability/<sid> for Level 1, and stage it to rebuilt_missing/<frozen_id>/.

    python3 stage_m34.py summary              -> JSON per scene on stdout (also ~/rss/m34/summary.json)
    python3 stage_m34.py push_l1 SID...       -> gs://.../to_gcp/doability/SID/{twin,isaac} (dq.py input)
    python3 stage_m34.py stage SID...         -> gs://.../rebuilt_missing/<frozen_id>/ + VERIFY.json
"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

H = Path.home(); R = H / "rss"; RES = R / "results"; LIVE = R / "robosimstudio/examples/live/twins"
B = "gs://rss-frozen1000-sync"
BR = json.loads((R / "m34/briefs.json").read_text())
MECH_KIND = {"plug": ("plugged",), "unplug": ("unplugged",), "snap": ("snapped",), "bag": ("closed",), "band": (), "stamp": ()}


def bid(sid):
    return sid.split("__", 1)[1]


def twin_of(sid):
    return LIVE / f"{sid}__claude"


def info(sid):
    st = RES / f"{sid}__claude" / "status.json"
    if not st.exists():
        return {"sid": sid, "state": "running" if (RES / f"{sid}__claude").exists() else "queued"}
    s = json.loads(st.read_text())
    iz = s.get("isaac") or {}
    att = s.get("attempts") or []
    kept = att[s.get("kept_attempt", len(att) - 1)] if att else {}
    v = kept.get("verdict") or {}
    t = twin_of(sid) / "task.json"
    checks, instr = [], None
    try:
        tj = json.loads(t.read_text()); instr = tj.get("instruction")
        checks = (tj.get("success") or {}).get("checks") or []
    except Exception:
        pass
    mech = [c for c in checks if c.get("measure") == "mechanism_state"]
    b = BR[bid(sid)]
    need = MECH_KIND.get(b["kind"], ())
    mech_ok = all(any(str(c.get("value")) == n for c in mech) for n in need) if need else None
    rep = ""
    try:
        rep = (twin_of(sid) / "REPORT.md").read_text(errors="replace")
    except OSError:
        pass
    return {"sid": sid, "state": "done", "frozen": b["frozen_scene_id"], "kind": b["kind"],
            "isaac_check_ok": iz.get("isaac_check_ok"), "validation_ok": iz.get("validation_ok"),
            "roundtrip_ok": iz.get("roundtrip_ok"), "verdict": v.get("class"), "why": v.get("why"),
            "tolerance": v.get("tolerance"), "attempts": [(a.get("mode"), (a.get("verdict") or {}).get("class")) for a in att],
            "instruction_same": instr == b["task"], "instruction": instr,
            "n_checks": len(checks), "mechanism_checks": [(c.get("args", {}).get("a"), c.get("op"), c.get("value")) for c in mech],
            "mechanism_required_present": mech_ok,
            "mechanism_not_modelled_reported": "MECHANISM NOT MODELLED" in rep.upper(),
            "cost_usd": (s.get("claude_usage") or {}).get("cost_usd"), "outcome": s.get("outcome"),
            "fidelity_review": (RES / f"{sid}__claude" / "NEEDS_REVIEW.md").exists()}


def cp_tree(src, dst):
    shutil.copytree(src, dst, symlinks=False, ignore=shutil.ignore_patterns("run", "__pycache__", "*.pyc", ".page_port"))


def push_l1(sid):
    with tempfile.TemporaryDirectory(dir=R / "m34") as d:
        d = Path(d); cp_tree(twin_of(sid), d / "twin"); shutil.copytree(RES / f"{sid}__claude" / "isaac", d / "isaac")
        subprocess.run(["gcloud", "storage", "rsync", "-r", str(d), f"{B}/to_gcp/doability/{sid}"], check=True,
                       capture_output=True)


def l1_result(sid):
    f = R / "doab_level1" / sid / "result.json"
    return json.loads(f.read_text()) if f.exists() else None


def stage(sid):
    i = info(sid); fid = bid(sid) if not BR[bid(sid)]["frozen_scene_id"].startswith("egoinfinity__") else BR[bid(sid)]["frozen_scene_id"]
    l1 = l1_result(sid)
    with tempfile.TemporaryDirectory(dir=R / "m34") as d:
        d = Path(d) / fid; d.mkdir()
        cp_tree(twin_of(sid), d / "twin")
        shutil.copytree(RES / f"{sid}__claude" / "isaac", d / "isaac")
        shutil.copy(RES / f"{sid}__claude" / "status.json", d / "status.json")
        for extra in ("NEEDS_REVIEW.md",):
            if (RES / f"{sid}__claude" / extra).exists():
                shutil.copy(RES / f"{sid}__claude" / extra, d / extra)
        logs = R / "runner/logs" / f"{sid}__claude"
        if logs.exists():
            (d / "logs").mkdir(); [shutil.copy(f, d / "logs" / f.name) for f in logs.glob("prompt_*.txt")]
        lv = R / "doab_level1" / sid / "out"
        if lv.exists():
            shutil.copytree(lv, d / "level1", ignore=shutil.ignore_patterns("*.mp4", "take*", "logs"))
        mc = R / "m34/mated" / sid / "mated_check.json"
        if mc.exists():
            shutil.copy(mc, d / "mated_check.json")
        verify = {"schema": "m34-verify/1", "frozen_scene_id": BR[bid(sid)]["frozen_scene_id"], "rss_scene_id": sid,
                  "how": "rebuilt from source clip with the RSS pipeline (runner.py, Claude), mechanism modelled",
                  "task_kept": i.get("instruction_same"), "instruction": i.get("instruction"),
                  "isaac_rest_check": {k: i.get(k) for k in ("isaac_check_ok", "validation_ok", "roundtrip_ok", "tolerance", "verdict", "why")},
                  "mechanism_checks": i.get("mechanism_checks"), "mechanism_required_present": i.get("mechanism_required_present"),
                  "mechanism_not_modelled_reported": i.get("mechanism_not_modelled_reported"),
                  "level1": {"verdict_line": l1.get("verdict_line"), "held": l1.get("held"), "scene_unchanged": l1.get("scene_unchanged"),
                             "cost_usd": round(sum(r.get("cost_usd") or 0 for r in l1.get("agent_runs") or []), 3)} if l1 else None,
                  "mated_self_check": (json.loads((R / "m34/mated" / sid / "mated_check.json").read_text())
                                       if (R / "m34/mated" / sid / "mated_check.json").exists() else None),
                  "m34_repairs": len(json.loads((RES / f"{sid}__claude" / "status.json").read_text()).get("m34_repairs") or []),
                  "claude_cost_usd_build": i.get("cost_usd"), "staged_by": "missing-34 agent, 2026-11-12/13; not on the NAS (release step needs the user's OK)"}
        (d / "VERIFY.json").write_text(json.dumps(verify, indent=1, ensure_ascii=False))
        subprocess.run(["gcloud", "storage", "rsync", "-r", "--delete-unmatched-destination-objects", str(d),
                        f"{B}/rebuilt_missing/{fid}"], check=True, capture_output=True)
    return fid


if __name__ == "__main__":
    cmd, sids = sys.argv[1], sys.argv[2:]
    if cmd == "summary":
        allsid = ["egoinfinity__" + k for k in BR if k != "0ebed0ea016d4819a9b14222c9d2e3db"]
        out = {s: info(s) for s in allsid}
        for s in out:
            if out[s]["state"] == "done":
                out[s]["l1"] = l1_result(s)
        (R / "m34/summary.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
        print(json.dumps(out, ensure_ascii=False))
    elif cmd == "push_l1":
        for s in sids:
            push_l1(s); print("pushed", s, flush=True)
    elif cmd == "stage":
        for s in sids:
            print("staged", s, "->", stage(s), flush=True)
