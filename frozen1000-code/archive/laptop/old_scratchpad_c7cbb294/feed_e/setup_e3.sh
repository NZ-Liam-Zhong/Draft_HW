cd ~/rss/runner
ps -eo pid,args | grep -E "bash /home/rss/rss/runner/[r]estart_pilot" || echo "no restart watcher"
sed -i "s#--gpus 0,1 --per-gpu 2 --agents claude --port-base 8100#--gpus 1 --per-gpu 2 --agents claude --port-base 8100#" start_claude_e.sh
sed -e "s#queue_claude_e2.csv --material \"\" --gpus 2 --per-gpu 2 --agents claude --port-base 8200#queue_claude_e3.csv --material \"\" --gpus 0 --per-gpu 2 --agents claude --port-base 8300#" -e "s#Second runner (2026-11-06 scale-up): GPU 2 x 2, ports 8200+#Third runner (2026-11-06 scale-up): GPU 0 x 2, ports 8300+#" -e "s#queue_claude_e2.csv (scene#queue_claude_e3.csv (scene#" start_claude_e2.sh > start_claude_e3.sh
chmod +x start_claude_e3.sh; [ -s queue_claude_e3.csv ] || echo scene_id,material > queue_claude_e3.csv
sed -i 's#"B": RUN + "/queue_claude_e2.csv"}#"B": RUN + "/queue_claude_e2.csv", "C": RUN + "/queue_claude_e3.csv"}#' e_state.py
sed -i 's#as GPUs 0,1 x 2#as GPU 1 x 2#' restart_pilot_e.sh
grep -h "^exec" start_claude_e*.sh; grep "QS =" e_state.py
