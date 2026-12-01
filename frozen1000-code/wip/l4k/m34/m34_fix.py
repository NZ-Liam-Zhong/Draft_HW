"""Targeted repair of a finished rebuild (same twin folder): one Claude session (30 min) told exactly what failed
(the mated-state self-check or Level 1's DOABILITY_L1.md), then the runner's own final check, Isaac export + gates,
and verdict. Appends the attempt to results/<name>/status.json (backup of the twin + isaac first).

    python3 m34_fix.py SID KEYFILE PORT REPORT_FILE
"""
import json, shutil, sys, time
from pathlib import Path

H = Path.home()
sys.path.insert(0, str(H / "rss/rss_real2sim_pipeline/runner"))
import runner  # noqa: E402
import retry  # noqa: E402

FIX_PROMPT = """REPAIR SESSION (benchmark rebuild, 2026-11-12). You built this twin earlier in this folder; it passed the
Isaac rest check, but its task cannot be completed in Isaac, for the reason below. Fix exactly that with the smallest
change, keep everything else (the task instruction, every object, every mechanism and every task.json check stay; only
trivial threshold tweaks are allowed). Deadline {deadline} ({minutes} min). The page is up on this folder.

WHAT FAILED:
{report}

THE RULE (the scene is rejected again if it fails):
- In its mated pose (plug seated at `mated`, cap snapped on its pin, seal closed) the moving part must clear EVERY
  static collider by at least 1 mm: the receptacle/socket body AND every slot, earth, face-detail or trim box on it.
  Make slot / earth / face-detail boxes visual-only (no collider) or flush with or behind the receptacle face; prongs and
  blades that go into slots are visual-only; or move `mated` out so nothing overlaps. Never lower break_force, make the
  part static/kinematic, or remove the mechanism or its check to get past this.
- Already-plugged parts (other adapters in the strip) follow the same rule at their own seated pose.
- Then check it yourself: set the joined state on the page (part at `mated`, mechanism plugged/snapped), settle 1 s
  with nothing holding it, and confirm the mechanism still reads joined and nothing jumps. Also run
  `~/rss/runner/isaac_try_c.sh start` / `result` after your last change (the rest check must still pass).
- Update REPORT.md (what you changed and why) and keep task.json and FIDELITY.md consistent. Stop when done.
"""


def main(sid, key, port, report_file):
    name = f"{sid}__claude"
    twin = runner.LIVE / "twins" / name; result = runner.RESULTS / name; logs = runner.LOGS / name
    logs.mkdir(parents=True, exist_ok=True)
    st = json.loads((result / "status.json").read_text())
    k = len(st.get("m34_repairs") or []) + 1
    bak = H / "rss/m34/bak" / f"{name}.r{k}"
    if not bak.exists():
        shutil.copytree(twin, bak / "twin", ignore=shutil.ignore_patterns("run"), symlinks=True)
        shutil.copytree(result / "isaac", bak / "isaac")
    report = Path(report_file).read_text()[:5000]
    env = runner.base_env(0)
    rec = {"mode": "m34_repair", "k": k, "started_at": runner.now(), "report": report[:600]}
    runner.kill_pages(twin)
    rec["up"] = runner.ctl_json(twin, ["up", "--port", str(port), "--timeout", "600"], env, timeout=700)
    (twin / ".page_port").write_text(str(port))
    seconds = 1800
    deadline = time.time() + seconds
    prompt = FIX_PROMPT.format(report=report, deadline=time.strftime("%H:%M:%S %Z", time.localtime(deadline)),
                               minutes=seconds // 60)
    (logs / f"prompt_m34_repair{k}.txt").write_text(prompt)
    runs = runner.run_agent(name, "claude", Path(key), twin, env, logs, prompt, deadline, mode="repair")
    rec["agent_run"] = {"exit": runs[-1]["exit"], "timed_out": runs[-1]["timed_out"],
                        "seconds": round(sum(r["seconds"] for r in runs), 1)}
    rec["check"] = runner.final_check(twin, env, port)
    rec["lint"] = runner.run_lint(twin, env, logs)
    runner.ctl_json(twin, ["quit"], env, timeout=60)
    runner.kill_pages(twin)
    rec["deliverables"] = runner.deliverables(twin)
    shutil.rmtree(result / "isaac", ignore_errors=True)
    rec["isaac"] = runner.isaac_export(twin, result / "isaac", 0, logs)
    rec["verdict"] = retry.classify(result / "isaac")
    rec["finished_at"] = runner.now()
    st.setdefault("m34_repairs", []).append(rec)
    st["isaac"] = rec["isaac"]
    st.setdefault("attempts", []).append({"mode": "m34_repair", "verdict": rec["verdict"]})
    st["kept_attempt"] = len(st["attempts"]) - 1
    try:
        st["claude_usage"] = runner.claude_usage_total(logs / "agent.jsonl")
    except Exception:  # noqa: BLE001
        pass
    (result / "status.json").write_text(json.dumps(st, indent=2, ensure_ascii=False))
    print(json.dumps({"sid": sid, "k": k, "verdict": rec["verdict"].get("class"), "isaac_ok": rec["isaac"].get("isaac_check_ok")}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4])
