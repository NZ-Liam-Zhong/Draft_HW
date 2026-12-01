"""rss-fix-l4k orchestrator for the missing-34 rebuilds (2026-11-12). Every 3 min:
  - summary of all rebuilds (stage_m34.py summary)
  - a finished rebuild that passed Isaac -> push to to_gcp/doability/<sid>, then Level 1 (dq.py, Claude, 30 min),
    at most 2 Level 1 sessions at once
  - Level 1 finished -> stage to rebuilt_missing/<frozen_id>/ with VERIFY.json
  - budget: stops when ~/rss/m34/STOP exists (the laptop writes it) or the total Claude cost passes BUDGET
State in ~/rss/m34/orch_state.json; log ~/rss/m34/orch.log.
"""
import json, subprocess, sys, time
from pathlib import Path

H = Path.home(); M = H / "rss/m34"; R = H / "rss"
PY = str(R / "robosimstudio/.venv/bin/python")
KEYS = [str(H / ".claude-rss/k1.env"), str(H / ".claude-rss/k2.env")]
BUDGET = 250.0
L1_SLOTS = 2
ST = M / "orch_state.json"


def log(m):
    with open(M / "orch.log", "a") as f:
        f.write(time.strftime("%Y-%m-%dT%H:%M:%SZ ", time.gmtime()) + m + "\n")


def l1_cost(sid):
    f = R / "doab_level1" / sid / "result.json"
    try:
        return sum(r.get("cost_usd") or 0 for r in json.loads(f.read_text()).get("agent_runs") or [])
    except Exception:
        return 0.0


def main():
    st = json.loads(ST.read_text()) if ST.exists() else {"pushed": [], "l1_started": [], "staged": [], "l1_procs": {}}
    k = 0
    while True:
        try:
            out = subprocess.run([PY, str(M / "stage_m34.py"), "summary"], capture_output=True, text=True, timeout=600).stdout
            summ = json.loads(out.strip().splitlines()[-1])
        except Exception as exc:  # noqa: BLE001
            log(f"summary failed: {exc}"); time.sleep(180); continue
        build = sum((v.get("cost_usd") or 0) for v in summ.values())
        l1 = sum(l1_cost(s) for s in st["l1_started"])
        (M / "cost.json").write_text(json.dumps({"build_usd": round(build, 2), "level1_usd": round(l1, 2),
                                                 "total_usd": round(build + l1, 2), "at": time.time()}))
        stop = (M / "STOP").exists() or build + l1 > BUDGET
        # running level1 procs
        live = {s: p for s, p in st["l1_procs"].items()
                if subprocess.run(["kill", "-0", str(p)], capture_output=True).returncode == 0}
        st["l1_procs"] = live
        for sid, v in summ.items():
            if v.get("state") != "done":
                continue
            if v.get("isaac_check_ok") and sid not in st["pushed"]:
                old = R / "doab_level1" / sid
                if old.exists():
                    old.rename(old.with_name(old.name + f".old{int(time.time())}"))
                try:
                    subprocess.run([PY, str(M / "stage_m34.py"), "push_l1", sid], check=True, capture_output=True, timeout=1800)
                    st["pushed"].append(sid); log(f"pushed {sid} for level1")
                except Exception as exc:  # noqa: BLE001
                    log(f"push {sid} failed: {exc}")
            if sid in st["pushed"] and sid not in st["l1_started"] and len(st["l1_procs"]) < L1_SLOTS and not stop:
                port = 8800 + (k % 20)
                p = subprocess.Popen([PY, str(R / "dq.py"), sid, "--key", KEYS[k % 2], "--port", str(port), "--minutes", "30",
                                      "--level", "level1", "--agent", "claude"], cwd=str(R),
                                     stdout=open(M / f"l1_{sid}.out", "w"), stderr=subprocess.STDOUT, start_new_session=True)
                k += 1; st["l1_started"].append(sid); st["l1_procs"][sid] = p.pid; log(f"level1 start {sid} pid {p.pid}")
            done_l1 = (R / "doab_level1" / sid / "result.json").exists() and sid not in st["l1_procs"]
            if sid in st["l1_started"] and done_l1 and sid not in st["staged"]:
                try:
                    subprocess.run([PY, str(M / "stage_m34.py"), "stage", sid], check=True, capture_output=True, timeout=1800)
                    st["staged"].append(sid); log(f"staged {sid}")
                except Exception as exc:  # noqa: BLE001
                    log(f"stage {sid} failed: {exc}")
        ST.write_text(json.dumps(st, indent=1))
        if stop:
            log(f"STOP/budget: build {build:.2f} + l1 {l1:.2f}; no new level1 starts")
        time.sleep(180)


if __name__ == "__main__":
    main()
