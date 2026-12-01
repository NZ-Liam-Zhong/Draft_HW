#!/bin/bash
# after the first pass: re-run the "new" variant of every scene whose new export started before patch2 (bags excluded)
cd ~/rss/agents/tri2; ST=$(cat work/patch2.stamp)
while kill -0 $(cat work/cmp.pid) 2>/dev/null; do sleep 30; done
for s in $(cat work/cmp_all.txt); do E=runs/$s/cmp/new.log/env.txt
  if [ -f $E ] && [ $(stat -c %Y $E) -lt $ST ]; then rm -rf runs/$s/cmp/new.log runs/$s/cmp/l1_new; echo $s; fi; done > work/cmp_stale.txt
xargs -P 3 -n 1 scripts/cmp_one.sh < work/cmp_stale.txt
echo done > work/cmp_rerun.done
