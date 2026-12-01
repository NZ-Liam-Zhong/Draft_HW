#!/bin/bash
# Log each key in ~/.codex-rss/keys.txt (one per line) into its own Codex home:
#   ~/.codex-rss/k1, k2, k3 ...  The batch runner spreads scenes across them.
# Keys are piped straight into `codex login`; nothing is printed.
set -euo pipefail
BASE=~/.codex-rss
n=0
while IFS= read -r key || [ -n "$key" ]; do
  key=$(printf %s "$key" | tr -d '\r' | sed -E 's/^[[:space:]]*(export[[:space:]]+)?[A-Za-z_][A-Za-z0-9_]*[[:space:]]*=//' | tr -d ' "'"'")
  [ -z "$key" ] && continue
  case "$key" in \#*) continue;; esac
  n=$((n+1)); home=$BASE/k$n; mkdir -p "$home"; chmod 700 "$home"
  [ -f ~/.codex/config.toml ] && [ ! -f "$home/config.toml" ] && cp ~/.codex/config.toml "$home/"
  printf %s "$key" | CODEX_HOME="$home" codex login --with-api-key >/dev/null 2>&1
  printf 'k%s: %s\n' "$n" "$(CODEX_HOME="$home" codex login status 2>&1 | head -1)"
done < "$BASE/keys.txt"
echo "$n key(s) logged in"
