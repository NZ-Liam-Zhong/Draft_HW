"""Pre-stage self-check (coordinator rule 2026-11-12): put every joinable mechanism the task checks into its JOINED
state (plug plugged, snap snapped, seal closed; the moving part at its mated pose, everything else as built), let go
for 1.5 s in Isaac (isaac_doab/level1.py), and require each weld to survive (state still joined).

    python3 mated_check.py SID      -> ~/rss/m34/mated/SID/mated_check.json  {"pass": bool, "mechs": {...}, "why": ...}
Scenes whose task has no joinable mechanism_state check get {"pass": true, "skipped": "no joinable mechanism"}.
"""
import json, subprocess, sys
from pathlib import Path

H = Path.home(); R = H / "rss"
JOINED = {"plugged": "plugged", "unplugged": "plugged", "snapped": "snapped", "separate": "snapped",
          "closed": "closed", "open": "closed", "joined": "joined", "seated": "seated", "threaded": "seated"}


def main(sid):
    name = f"{sid}__claude"
    twin = R / "robosimstudio/examples/live/twins" / name
    bundle = R / "results" / name / "isaac"
    out = R / "m34/mated" / sid
    out.mkdir(parents=True, exist_ok=True)
    res = {"sid": sid}
    try:
        checks = (json.loads((twin / "task.json").read_text()).get("success") or {}).get("checks") or []
    except Exception as exc:  # noqa: BLE001
        res.update(passed=False, why=f"no task.json: {exc}")
        return finish(out, res)
    goal = {}
    for c in checks:
        if c.get("measure") == "mechanism_state" and str(c.get("value")) in JOINED:
            a = (c.get("args") or {}).get("a")
            if a:
                goal[a] = JOINED[str(c["value"])]
    if not goal:
        res.update(passed=True, skipped="no joinable mechanism_state check in task.json")
        return finish(out, res)
    g = out / "goal_mated.json"
    g.write_text(json.dumps({"poses": {}, "joints": {}, "mechanisms": goal}))
    log = out / "level1.log"
    with open(log, "w") as f:
        rc = subprocess.run([str(R / "isaac/bin/python"), str(R / "isaac_doab/level1.py"), "--bundle", str(bundle),
                             "--twin", str(twin), "--goal", str(g), "--out", str(out / "level1"), "--seconds", "1.5",
                             "--gpu", "0"], stdout=f, stderr=subprocess.STDOUT, timeout=1500,
                            env=dict(__import__("os").environ, OMNI_KIT_ACCEPT_EULA="YES")).returncode
    try:
        r = json.loads((out / "level1/level1_result.json").read_text())
    except Exception:
        res.update(passed=False, why=f"level1.py produced no result (exit {rc}); see {log}")
        return finish(out, res)
    seen = {}
    for c in r.get("checks") or []:
        ck = c.get("check") or {}
        a = (ck.get("args") or {}).get("a")
        if ck.get("measure") == "mechanism_state" and a in goal:
            seen[a] = {"wanted": goal[a], "got": c.get("value"), "detail": c.get("detail")}
    bad = {a: v for a, v in seen.items() if v["got"] != v["wanted"]}
    missing = [a for a in goal if a not in seen]
    res.update(mechs=seen, applied=r.get("goal_applied"), finite=r.get("finite"),
               passed=bool(r.get("finite")) and not bad and not missing,
               why=("; ".join(f"{a}: wanted {v['wanted']}, read {v['got']} after 1.5 s "
                              f"(pos err {((v.get('detail') or {}).get('pos_err_m'))} m)" for a, v in bad.items())
                    + (f"; not measured: {missing}" if missing else "") + ("" if r.get("finite") else "; non-finite"))
               or "every joined mechanism held for 1.5 s")
    return finish(out, res)


def finish(out, res):
    (out / "mated_check.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: res.get(k) for k in ("sid", "passed", "why", "skipped")}))
    return res


if __name__ == "__main__":
    main(sys.argv[1])
