R=~/rss/film_reexport; D=$R/start_test2/egoinfinity__GX011507_26a25e1d2475; cd ~/rss/robosimstudio
PYTHONPATH=$R/pipe:$R/tools/hooks:$HOME/rss/robosimstudio timeout 1500 .venv/bin/python -m rss_isaac_export $D/in/twin --out $D/isaac_rerun --settle 100 > $D/export_rerun.log 2>&1; echo DONE > $D/rerun.done
