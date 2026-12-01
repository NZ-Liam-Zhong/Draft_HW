# control: export with the LIVE film pipe + isaac_check only. ctl.sh SID
S=$1; R=~/rss/film_reexport_x0; OUT=$R/out/$S/isaac; LOG=$R/logs/$S; mkdir -p $LOG; rm -rf $R/out/$S; mkdir -p $R/out/$S
export OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
cd ~/rss/robosimstudio
PYTHONPATH=$R/pipe:$HOME/rss/robosimstudio timeout 1500 .venv/bin/python -m rss_isaac_export ~/rss/film_reexport/src/$S/twin --out $OUT --settle 100 > $LOG/export.log 2>&1; echo $? > $LOG/export.exit
timeout 1200 ~/rss/isaac/bin/python $R/pipe/rss_isaac_export/isaac_check.py $OUT --gpu 0 > $LOG/isaac_check.log 2>&1; echo $? > $LOG/ic.exit
