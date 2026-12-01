#!/bin/bash
# l2wait.sh: wait up to ~100 s for any dev-run completion; print the status line.
st() {
 a=$(ssh -n -o BatchMode=yes -o ConnectTimeout=15 rss-fix-l4d.asia-southeast1-c.domino-514406 'grep -c "^EP " ~/rss/doab_level2gap/dev/edgepush/ep.out 2>/dev/null')
 b=$(ssh -n -o BatchMode=yes -o ConnectTimeout=15 rss-fix-l4b.asia-southeast1-a.domino-514406 'grep -c RUNDONE ~/rss/doab_level2gap/dev/fea70b/g1.log 2>/dev/null')
 c=$(ssh -n -o BatchMode=yes -o ConnectTimeout=15 rss-fix-l4.asia-southeast1-a.domino-514406 'cat ~/rss/doab_level2gap/dev/artfix/g*.log 2>/dev/null | grep -c ARTDONE')
 d=$(ssh -n -o BatchMode=yes -o ConnectTimeout=15 rss-fix-l4.asia-southeast1-a.domino-514406 'grep -c ARTREG ~/rss/doab_level2gap/dev/artfix/reg.out 2>/dev/null')
 echo "ep=$a fea=$b art=$c reg=$d"
}
s0=$(st); end=$((SECONDS+100))
while [ $SECONDS -lt $end ]; do sleep 20; s=$(st); [ "$s" != "$s0" ] && { echo "CHANGED $s0 -> $s"; exit 0; }; done
echo "same $s0"
