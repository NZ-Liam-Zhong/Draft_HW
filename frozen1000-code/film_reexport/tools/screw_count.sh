#!/bin/bash
# screw_count.sh: screw/clamp batch counts from the bucket (local gsutil on l4j)
B=gs://rss-frozen1000-sync/film_reexport; cd ~/rss/film_reexport
gsutil ls "$B/out/*/SCREW" 2>/dev/null | awk -F/ '{print $(NF-1)}' | sort > /tmp/screw_done.txt
cut -d" " -f1 tools/q_screw.txt | sort > /tmp/screw_q.txt; comm -12 /tmp/screw_q.txt /tmp/screw_done.txt > /tmp/screw_d.txt
echo "done $(wc -l < /tmp/screw_d.txt)/187 | by result: $( [ -s /tmp/screw_d.txt ] && gsutil cat $(sed "s#.*#$B/out/&/SCREW#" /tmp/screw_d.txt) 2>/dev/null | awk '{print $1}' | sort | uniq -c | tr '\n' ' ') | claims $(gsutil ls $B/claims_screw/ | wc -l) | uploads $(gsutil ls "$B/src/*/NASCOPY" | wc -l)/114"
