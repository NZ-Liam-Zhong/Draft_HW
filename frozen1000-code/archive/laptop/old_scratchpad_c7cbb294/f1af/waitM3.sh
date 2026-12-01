for i in $(seq 240); do
 o=$(ssh -o BatchMode=yes -o ConnectTimeout=20 rss-fix-l4h.asia-southeast1-c.domino-514406 'md5sum ~/rss/isaac_doab/level1.py ~/rss/isaac_doab/doab_eval.py | cut -c1-8 | tr "\n" " "' 2>/dev/null)
 case "$o" in "471fbd16 9187b244 "|"") sleep 60;; *) echo "CHANGE $o"; exit 0;; esac
done; echo TIMEOUT
