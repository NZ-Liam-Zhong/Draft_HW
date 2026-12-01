#!/bin/bash
# Daily lessons digest on the GCP build data (2026-11-13, user-approved data-source switch).
# The old source (AutoDL rss-d-u) is offline since 2026-11-09. Builds now run on rss-fix-l4k (~/rss/results/<scene>__claude,
# attempts in ~/rss/attempts). This mirrors only the small report files (status.json, isaac/*.json, *.diff, REPORT*.md)
# into a local folder, then runs the unchanged digest on it with l4k as the attempts host.
#   usage: bash lint/digest_gcp.sh [HOURS]   -> writes lint/digest_<date>.md
set -u
SP=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
H=${1:-24}
HOST=rss-fix-l4k.asia-southeast1-c.domino-514406
MIRROR=$SP/lint/gcp_results
mkdir -p "$MIRROR"
nice -n 19 rsync -a --timeout=120 -e "ssh -o BatchMode=yes -o ConnectTimeout=20" \
  --include='*/' --include='status.json' --include='isaac/*.json' --include='*.diff' --include='REPORT*.md' --include='lint.json' \
  --exclude='*' --prune-empty-dirs "$HOST:rss/results/" "$MIRROR/" 2>&1 | tail -2
cd "$SP" && nice -n 19 python3 lint/src/lessons_digest.py --hours "$H" --root "$MIRROR" --attempts-host "$HOST" \
  --notes hand_fix.txt > "lint/digest_$(date +%F).md" 2>&1
echo "wrote lint/digest_$(date +%F).md"
