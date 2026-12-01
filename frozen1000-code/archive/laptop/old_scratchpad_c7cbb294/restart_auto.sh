#!/bin/bash
for p in $(pgrep -f "bash /home/test/rss/auto_l2op.sh"); do [ "$p" != "$$" ] && kill $p 2>/dev/null; done
echo "$(hostname) old loop log:"; tail -5 ~/rss/auto_l2op/loop.log 2>/dev/null
for f in l2x_a.txt l2x_batch1.txt l2x_d.txt l2x_f.txt; do [ -f ~/rss/$f ] || cp /tmp/$f ~/rss/$f; done
cp /tmp/auto_l2op.sh ~/rss/.auto_l2op.sh.tmp && mv -f ~/rss/.auto_l2op.sh.tmp ~/rss/auto_l2op.sh
sleep 1
bash ~/rss/start_auto_l2op.sh
