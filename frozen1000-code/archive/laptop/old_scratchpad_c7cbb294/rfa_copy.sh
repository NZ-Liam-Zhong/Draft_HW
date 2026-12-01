H=rss-fix-l4d.asia-southeast1-c.domino-514406
while IFS=$'\t' read s p f; do
  [ -d "$p" ] || { echo "MISSING $s"; continue; }
  (cd "$p" && tar cf - --exclude=physics.json.gz --exclude=granular --exclude=scene.usda --exclude=deps . 2>/dev/null) | ssh -o BatchMode=yes $H "mkdir -p ~/rfa_audit/pk/$s && tar xf - -C ~/rfa_audit/pk/$s" && echo "OK $s" || echo "FAIL $s"
done < rfa_list.tsv
echo COPYDONE
