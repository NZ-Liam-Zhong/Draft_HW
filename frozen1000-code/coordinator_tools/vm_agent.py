#!/usr/bin/env python3
"""vm_agent.py NAME --key ~/.claude-rss/k1.env [--budget-usd 40] [--max-sessions 12] [--session-minutes 90]

Runs a long-lived headless Claude Code agent ON THIS VM, billed to the API key file (never read or printed here
beyond the runner's claude_env parser). Coordinator 2026-11-14: moves heavy agents off the user's Claude Code plan.

Layout (~/rss/agents/NAME/):
  PROMPT.md   standing brief (written by the coordinator)
  STATE.md    the agent's own state; it must keep this current (read back at every session start)
  inbox.md    messages from the coordinator (append-only; the agent records what it has handled in STATE.md)
  OUT.md      the agent's reports to the coordinator (append-only; one '## <UTC> <title>' section per report)
  DONE        agent creates it when all work is finished -> loop exits
  STOP        coordinator creates it to stop after the current session
  sessions/<n>.jsonl  stream-json logs; cost.tsv  per-session cost; loop.log
Each session = one `claude -p` run with PROMPT + STATE + unhandled inbox; the loop restarts it until DONE/STOP,
the budget, or max sessions. An idle session (agent waiting on others) should end by itself; the loop then waits
--idle-wait seconds before the next session unless inbox.md changed.
"""
import argparse, json, os, subprocess, sys, time
from pathlib import Path

sys.path.insert(0, str(Path.home() / "rss" / "rss_real2sim_pipeline" / "runner"))
import runner  # noqa: E402  claude_env (key parsed, never printed), CLAUDE_BIN, CLAUDE_MODEL

RULES = """
## How you work (headless VM agent)
- You run unattended on this VM, billed to an API key. Be economical: read only what you need (grep, head, tail),
  never cat huge logs or transcripts, and end the session as soon as you are only waiting on others.
- Keep STATE.md current (what is done, running PIDs, next steps, who you wait on). It is your memory between sessions.
- Report to the coordinator ONLY by appending to OUT.md: '## <UTC time> <short title>' then a few plain lines.
  Report milestones, results, decisions needed (with options and your recommendation) and problems. No chatter.
- Read inbox.md at session start; note in STATE.md which inbox items you handled.
- Other agents and deploys: you cannot message other agents or run shared_deploy.py. To get a deploy, a release
  or a message to another agent, write a '## <UTC> REQUEST: ...' section in OUT.md with exact paths/md5s.
- Create the file DONE (next to this STATE.md) only when everything in your brief is finished.
- Standing rules: never pkill or kill broadly (kill by PID, own job paths only); never read or print credentials;
  no git commits; no gcloud account switching; keep VM load under 1.2x cores; never use rss-fix-l4i (gates);
  if a command is refused or fails for permissions, report it in OUT.md, never work around it; mechanisms and
  materials must be modelled (no proxies, no rigid stand-ins, no dropped or relaxed checks).
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name"); ap.add_argument("--key", required=True)
    ap.add_argument("--budget-usd", type=float, default=0.0)  # 0 = no cap (user 2026-11-14)
    ap.add_argument("--max-sessions", type=int, default=100000)
    ap.add_argument("--session-minutes", type=int, default=90)
    ap.add_argument("--idle-wait", type=int, default=900)
    a = ap.parse_args()
    d = Path.home() / "rss" / "agents" / a.name
    (d / "sessions").mkdir(parents=True, exist_ok=True)
    for f in ("STATE.md", "inbox.md", "OUT.md"):
        (d / f).touch()
    log = open(d / "loop.log", "a", buffering=1)
    spent = sum(float(l.split("\t")[1]) for l in open(d / "cost.tsv")) if (d / "cost.tsv").exists() else 0.0
    n = len(list((d / "sessions").glob("*.jsonl")))
    while True:
        if (d / "DONE").exists() or (d / "STOP").exists():
            log.write(f"{time.strftime('%FT%TZ', time.gmtime())} exit: {'DONE' if (d/'DONE').exists() else 'STOP'}\n"); return
        if (a.budget_usd > 0 and spent >= a.budget_usd) or n >= a.max_sessions:
            with open(d / "OUT.md", "a") as o:
                o.write(f"\n## {time.strftime('%FT%TZ', time.gmtime())} LOOP STOPPED (budget ${spent:.2f} / sessions {n})\n"
                        "Raise --budget-usd/--max-sessions or replace the agent.\n")
            log.write(f"exit: budget/sessions spent={spent:.2f} n={n}\n"); return
        prompt = ((d / "PROMPT.md").read_text() + RULES + f"\n## Your files\nAgent dir: {d}\n\n## STATE.md (yours)\n"
                  + ((d / "STATE.md").read_text() or "(empty: first session)") + "\n\n## inbox.md (from the coordinator)\n"
                  + ((d / "inbox.md").read_text() or "(empty)") + "\n")
        env = runner.claude_env(dict(os.environ), Path(os.path.expanduser(a.key)))
        cmd = [runner.CLAUDE_BIN, "-p", "--model", runner.CLAUDE_MODEL, "--output-format", "stream-json", "--verbose",
               "--permission-mode", "bypassPermissions"]
        n += 1; t0 = time.time(); inbox_m = (d / "inbox.md").stat().st_mtime
        log.write(f"{time.strftime('%FT%TZ', time.gmtime())} session {n} start (spent ${spent:.2f})\n")
        with open(d / "sessions" / f"{n:03d}.jsonl", "w") as out:
            try:
                subprocess.run(cmd, input=prompt, text=True, stdout=out, stderr=subprocess.STDOUT, env=env,
                               cwd=str(Path.home() / "rss"), timeout=a.session_minutes * 60)
            except subprocess.TimeoutExpired:
                log.write("session timeout\n")
        cost = 0.0
        for line in open(d / "sessions" / f"{n:03d}.jsonl", errors="replace"):
            if '"type":"result"' in line.replace(" ", ""):
                try: cost = float(json.loads(line).get("total_cost_usd") or 0)
                except Exception: pass
        spent += cost
        with open(d / "cost.tsv", "a") as c:
            c.write(f"{n}\t{cost:.4f}\t{int(time.time()-t0)}s\n")
        log.write(f"session {n} end cost ${cost:.2f} total ${spent:.2f}\n")
        # idle back-off unless the coordinator wrote to the inbox meanwhile
        t_end = time.time() + (a.idle_wait if time.time() - t0 < 300 else 30)
        while time.time() < t_end and (d / "inbox.md").stat().st_mtime == inbox_m and not (d / "STOP").exists():
            time.sleep(20)


if __name__ == "__main__":
    main()
