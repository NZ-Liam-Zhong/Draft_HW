cd ~/rss; mkdir -p fixes/l2
python3 dq_fixed_hold.py egoinfinity__GX011133_b4e4e51e327b --key ~/.claude-rss/k1.env --port 8601 --level level2 --minutes 60 > fixes/l2/hold_GX011133.log 2>&1 &
python3 dq_fixed_hold.py egoinfinity__raw_81aae0002258 --key ~/.claude-rss/k2.env --port 8701 --level level2 --minutes 60 > fixes/l2/hold_raw81aae.log 2>&1 &
wait; echo HOLDDONE >> fixes/l2/queue.log
