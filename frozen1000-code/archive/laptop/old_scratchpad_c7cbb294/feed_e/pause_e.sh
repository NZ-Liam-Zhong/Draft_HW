# E side: quality pause (coordinator 2026-11-06 ~23:55 UTC): stop my watchers, keep unstarted queued jobs from starting.
kill 83166 91762 117819 2>/dev/null; sleep 1
ps -eo pid,args | grep -E "bash /home/rss/rss/runner/[r]e|bash /home/rss/rss/runner/[b]locked" || echo "watchers stopped"
for q in queue_claude_e.csv queue_claude_e2.csv queue_claude_e3.csv; do
  while IFS=, read -r s m; do [ "$s" = scene_id ] && continue; [ -n "$s" ] || continue
    [ -d ~/rss/results/${s}__claude ] && continue
    for f in job.json job.json.later; do [ -e ~/rss/sources/$s/$f ] && mv -n ~/rss/sources/$s/$f ~/rss/sources/$s/job.json.paused && echo "paused $s ($f, $q)"; done
  done < ~/rss/runner/$q
done
echo "running now:"; for d in ~/rss/results/*__claude; do [ -e $d/status.json ] || basename $d; done
