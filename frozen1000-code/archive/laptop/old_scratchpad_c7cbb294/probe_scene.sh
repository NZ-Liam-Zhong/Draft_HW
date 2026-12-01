# usage: bash -s SID "GLIST" [--requeue]   (stops an earlier probe loop for SID first)
SID=$1; GLIST=$2; RQ=$3
for p in $(pgrep -f "probe_loop_$SID"); do [ "$p" != "$$" ] && kill $p 2>/dev/null; done
bash ~/rss/install_level2op.sh | tail -1
cd ~/rss
cat > /tmp/probe_loop_$SID.sh <<EOS
cd ~/rss
for g in $GLIST; do robosimstudio/.venv/bin/python retest_start.py $SID \$g $RQ; done > probe_$SID.out 2>&1
EOS
setsid nohup bash /tmp/probe_loop_$SID.sh < /dev/null > /dev/null 2>&1 &
echo "$(hostname): probing $SID groups $GLIST $RQ"
