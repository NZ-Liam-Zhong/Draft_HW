set -a; . /home/rss/.codex-rss-azure/azure.env; set +a
export CODEX_HOME=/home/rss/.codex-rss/k_az HTTPS_PROXY=http://127.0.0.1:18888 HTTP_PROXY=http://127.0.0.1:18888
cd /home/rss/tmp/cftest
for f in "$@"; do
  out=$(echo "In one sentence, what is on the table in the attached image?" | timeout 180 codex exec --skip-git-repo-check --dangerously-bypass-approvals-and-sandbox -i $f - 2>&1 | tail -4 | tr '\n' ' ' | cut -c1-300)
  echo "$f => $out" | grep -oiE 'content policy violation|.{0,0}' >/dev/null
  if echo "$out" | grep -qi 'content policy'; then echo "$f: BLOCKED"; else echo "$f: OK: $out"; fi
done
