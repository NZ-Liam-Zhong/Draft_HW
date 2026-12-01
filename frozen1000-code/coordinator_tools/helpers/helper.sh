#!/usr/bin/env bash
# Run a headless Claude Code helper on the operator's API key (not the weekly plan); the key goes only into this
# process's environment and is never printed. Report -> $OUT_DIR/<name>.md, log -> <name>.log.
#   helper.sh <name> <model: sonnet|opus|haiku> <key: 1|2> <prompt-file>
set -u
name=$1; model=$2; k=$3; pf=$4
OUT_DIR=${OUT_DIR:-/tmp/claude-1001/-/2aaf8f4d-e68c-4f9c-91f1-b2a0089b81d1/scratchpad/helpers}
mkdir -p "$OUT_DIR"
key=$(grep "^ANTHROPIC_API_KEY_${k}=" ~/.config/anthropic/keys.env | head -1 | cut -d= -f2- | tr -d '\r\n')
[ -n "$key" ] || { echo "no key $k"; exit 2; }
RULES='HARD RULES: never move the robot or run anything that talks to 10.0.0.253 (station.py in confirm/real mode, run_graph.py --mode confirm, thor_client); dry mode only. Never start/stop/create GCP VMs. No git commit/push. The laptop overheats: no long or heavy local compute (keep any command under ~2 min CPU). Never print secrets or API keys. Finish by writing a concise report (under 400 words) as your final message.'
cd ~/Lambda2/autonomy
ANTHROPIC_API_KEY="$key" CLAUDE_CODE_USE_BEDROCK= claude -p "$RULES

$(cat "$pf")" --model "$model" --permission-mode acceptEdits \
  --allowedTools "Read,Edit,Write,Grep,Glob,Bash" --output-format text > "$OUT_DIR/$name.md" 2> "$OUT_DIR/$name.log"
echo "helper $name done: $OUT_DIR/$name.md ($(wc -w < "$OUT_DIR/$name.md") words)"
