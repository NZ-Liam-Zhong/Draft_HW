for d in ~/rss/robosimstudio/examples/live/twins/*level2gap_g*; do
 b=$(basename $d)
 echo "$b" | grep -qE "3da8c7b7.*_g(11|14|23|29|32|35)$|GX011061.*_g2$|d40ab1d18fd045e2ac0ba1a564e4dc43__level2gap_g23$|6006659a86c0__level2gap_g1$|019fe629.*t0090__level2gap_g0$" || continue
 for L in $(ls $d/doability/level2gap_run*.log 2>/dev/null | tail -1); do
  echo "=== $b $(basename $L) $(stat -c %y $L | cut -c1-16)"
  grep -E "GAPNODE (start|fail|ok|done)|planner: .* -> /|chosen|closed widths|held by|object moved" $L | sed -E "s/\[routine\] //" | cut -c1-260
 done
done
