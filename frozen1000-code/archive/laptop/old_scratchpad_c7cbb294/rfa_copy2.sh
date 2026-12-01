H=rss-fix-l4d.asia-southeast1-c.domino-514406
cd /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad
while IFS=$'\t' read s p f; do
  nice -n 15 python3 -I rfa_tools/reduce.py "$p" | gzip -1 | ssh -o BatchMode=yes $H "mkdir -p ~/rfa_audit/red && cat > ~/rfa_audit/red/$s.json.gz" && echo "OK $s" || echo "FAIL $s"
done < rfa_list.tsv
echo COPYDONE
