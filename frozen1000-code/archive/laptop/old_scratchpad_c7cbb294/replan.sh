bash ~/rss/install_level2op.sh | tail -1
cd ~/rss; ls rescore_loose.py >/dev/null || { echo "no rescore_loose.py"; exit 0; }
S=~/rss/auto_l2op
for f in $S/planned/*; do
  [ -f "$f" ] || continue
  sid=$(basename $f); grep -q '^DOABLE' $f && continue
  robosimstudio/.venv/bin/python plan_level2op.py $sid --queue $S/q_$sid.txt.new --plan $S/plan_$sid.tsv >> $S/plan.log 2>&1 && mv -f $S/q_$sid.txt.new $S/q_$sid.txt
  echo "$sid: $(wc -l < $S/q_$sid.txt) queued-by-action: $(paste -sd' ' $S/q_$sid.txt | tr '\t' ':')"
done
tail -3 $S/plan.log
