#!/usr/bin/env python3
"""Fake Claude Code CLI for the runner tests: reads the prompt on stdin, acts in the twin (cwd) per the scenario
file $FAKE_SCEN (JSON list, one entry per invocation), prints stream-json events. Logs argv + prompt head."""
import json, os, sys, time
from pathlib import Path

prompt = sys.stdin.read()
state = Path(os.environ["FAKE_STATE"])
n = int(state.read_text()) if state.exists() else 0
state.write_text(str(n + 1))
steps = json.loads(Path(os.environ["FAKE_SCEN"]).read_text())
step = steps[min(n, len(steps) - 1)]
with open(os.environ["FAKE_LOG"], "a") as f:
    f.write(json.dumps({"call": n, "argv": sys.argv[1:], "prompt_head": prompt[:160],
                        "has_full_prompt": "## The method" in prompt, "continuing": "CONTINUING THIS BUILD" in prompt,
                        "reasons": [l for l in prompt[:2500].splitlines() if l.startswith("- ")][:5] if "CONTINUING THIS BUILD" in prompt else [],
                        "fidelity_repair": "REPAIR SESSION (fidelity)" in prompt,
                        "isaac_repair": prompt.lstrip().startswith("REPAIR SESSION. ")
                                        or "\nREPAIR SESSION. " in prompt,
                        "fresh_brief_checklist": "object checklist against the evaluation" in prompt
                                                 and "PREVIOUS ATTEMPT IN THIS JOB" in prompt}) + "\n")
twin = Path.cwd()
sid = step.get("sid", f"sess-{n}")
print(json.dumps({"type": "system", "subtype": "init", "session_id": sid}), flush=True)
run = twin / "run"
run.mkdir(exist_ok=True)
k0 = len(list(run.glob("cmp_*_beside.png")))
for i in range(step.get("compares", 0)):
    (run / f"cmp_{k0 + i + 1:03d}_beside.png").write_bytes(b"png")
    (run / f"cmp_{k0 + i + 1:03d}_look.png").write_bytes(b"png")
if step.get("deliver", True):
    (twin / "task.json").write_text(json.dumps({"instruction": "x", "success": {"checks": [1]}}))
    (twin / "REPORT.md").write_text("# report\n" + "x" * 400)
if "fidelity" in step:
    rows = "\n".join(f"| {o} | {o} | {p} | 1 / 1 | {s} | {c} | - |" for o, p, s, c in step["fidelity"])
    (twin / "FIDELITY.md").write_text("# Fidelity\n\n| object | scene.py names | present | count (video / scene) | "
                                      "shape matched | colour matched | notes |\n|---|---|---|---|---|---|---|\n"
                                      + rows + "\n\n## Known differences\n- none\n")
if "lint_specs" in step:  # what the built scene holds (the harness's fake lint writes it to lint.json)
    (twin / "fake_specs.json").write_text(json.dumps(step["lint_specs"]))
time.sleep(step.get("sleep", 0.2))
err = step.get("error", False)
print(json.dumps({"type": "result", "subtype": "error_during_execution" if err else "success", "is_error": err,
                  "session_id": sid, "usage": {"input_tokens": 10, "output_tokens": 5}, "total_cost_usd": 0.001,
                  "num_turns": 3, "result": "done"}), flush=True)
sys.exit(step.get("exit", 0))
