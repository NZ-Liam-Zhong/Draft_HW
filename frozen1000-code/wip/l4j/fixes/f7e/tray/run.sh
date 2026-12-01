cd ~/rss/fixes/f1s/tray; export TW=$PWD PYTHONPATH=$HOME/rss/robosimstudio:$HOME/rss/rss_real2sim_pipeline
for v in free static; do VARIANT=$v timeout 1200 nice ~/rss/robosimstudio/.venv/bin/python tray_probe_run.py tray_probe_scene.py > out_$v.log 2>&1; done; echo done > probe.done
