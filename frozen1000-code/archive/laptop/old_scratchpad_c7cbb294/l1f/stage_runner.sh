#!/bin/bash
# wait for the old unthrottled uploads (exact PIDs) to finish, then upload remaining scenes 3 at a time
cd "$(dirname "$0")"
for p in 2012513 2012514 2012515 2012516 2012518 2012520 2012522 2012524; do while kill -0 $p 2>/dev/null; do sleep 5; done; done
grep '^ok ' staged.log | awk '{print $2}' > staged_ok.txt
while IFS=$'\t' read -r src dst; do grep -qxF "${dst##*/}" staged_ok.txt || printf '%s\n%s\n' "$src" "$dst"; done < upload.tsv | xargs -n2 -P3 ./stage.sh >> staged.log 2>&1
echo "runner done" >> staged.log
