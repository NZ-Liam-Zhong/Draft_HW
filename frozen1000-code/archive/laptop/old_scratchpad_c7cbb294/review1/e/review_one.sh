#!/bin/bash
# review_one.sh <job_dir> <key 1|2>: one visual review with Claude Sonnet (headless Claude Code, Read tool only).
# Env/flags mirror runner.py claude_env(): key file sourced here only (never printed), proxy, no telemetry.
# Writes <job_dir>/out.json (CLI json result) and <job_dir>/err.txt.
J=$1; K=/home/rss/.claude-rss/k${2:-1}.env
cd "$J" || exit 2
export PATH=/home/rss/.claude-cli/bin:/autodl-fs/data/rss/shared/nvm/versions/node/v22.23.4/bin:$PATH
mkdir -p /home/rss/tmp; export TMPDIR=/home/rss/tmp
set -a; . "$K" >/dev/null 2>&1; set +a
unset ANTHROPIC_AUTH_TOKEN
export CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 DISABLE_AUTOUPDATER=1
P=http://127.0.0.1:18898
export HTTPS_PROXY=$P HTTP_PROXY=$P https_proxy=$P http_proxy=$P NO_PROXY=localhost,127.0.0.1,::1 no_proxy=localhost,127.0.0.1,::1
rm -f out.json err.txt
timeout -k 20 ${REVIEW_TIMEOUT:-360} claude -p --model claude-sonnet-5-5 --output-format json \
  --tools Read --allowed-tools Read --max-turns 6 --no-session-persistence --strict-mcp-config \
  --disable-slash-commands --setting-sources "" --system-prompt-file /home/rss/review1/system.md \
  < prompt.txt > out.json 2> err.txt
echo "exit $?" >> err.txt
