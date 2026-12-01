## Claude agent (2026-11-06, user approved)
- Claude Code CLI 2.1.319 for rss: `/home/rss/.claude-cli/bin/claude` (npm prefix on E root disk; node from shared nvm v22).
- `~/rss/robosimstudio` now points at `rss-home/robosimstudio_e`, a LOCAL symlink farm of the shared checkout
  (every entry links to shared) except `examples/live/{twins,run}`, which are real local dirs. So the stock runner,
  the empty-scene check in retry.py and pull_results.py all find E's twins at `~/rss/robosimstudio/examples/live/twins`
  without touching the shared twins dir. Undo: `ln -sfn /root/autodl-fs/rss/shared/robosimstudio rss-home/robosimstudio`.
- Runner: `~/rss/runner/start_claude_e.sh` (as rss; `--agents claude --gpus 0,1 --per-gpu 1`, queue
  `~/rss/runner/queue_claude_e.csv`). Smoke test: `~/rss/runner/claude_smoke.sh [k1|k2]`.
- AutoDL gets HTTP 403 "Request not allowed" from api.anthropic.com directly: the agent needs the laptop's
  Anthropic-only CONNECT proxy reverse-tunnelled to E 127.0.0.1:18898 (RSS_CLAUDE_PROXY).
- Keys: /home/rss/.claude-rss/k{1,2}.env (600). Never print them; the runner parses them into the agent env only.
