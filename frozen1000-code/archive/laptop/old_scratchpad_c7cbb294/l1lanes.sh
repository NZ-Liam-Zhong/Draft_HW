cd ~/rss
stage() { n=$1; sid=${n%__claude}; G=gs://rss-frozen1000-sync/fixes_staged/$sid/as_doability
  gsutil -q -m rsync -r -x "run/.*|__pycache__/.*" robosimstudio/examples/live/twins/$n $G/twin
  gsutil -q -m rsync -r results/$n/isaac $G/isaac
  gsutil -q -m rsync -r gs://rss-frozen1000-sync/from_gcp/doability_level1/$sid/doability $G/level1 2>/dev/null || true
  echo staged $sid; }
lane1() { for n in holoassist__z095-july-11-22-marius_assemble__claude openaoe__raw_019ff51b-af4e-4b04-941a-c09ca3cc4752_seg_6__t0128__claude; do stage $n; python3 dq_fixed.py ${n%__claude} --key ~/.claude-rss/k1.env --port 8611 --level level1 --minutes 30 > fixes/l1_${n%__claude}.log 2>&1; done; }
lane2() { n=reka__46e2faf5-c805-41a2-8c62-e6e5fb993684__t0009__claude; stage $n; python3 dq_fixed.py ${n%__claude} --key ~/.claude-rss/k2.env --port 8711 --level level1 --minutes 30 > fixes/l1_${n%__claude}.log 2>&1
  cd ~/rss/fixes; python3 e_agent.py ~/.claude-rss/k2.env ~/rss/fixes/E_pkgs/eval_4__raw_7543ceeac700 >> e_agent3.log 2>&1; }
lane1 & lane2 & wait; echo L1LANESDONE >> ~/rss/fixes/l1lanes.done
