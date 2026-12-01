# runmini.sh ARM(live|stage) MINI STEPS
A=$1; M=$(readlink -f $2); S=${3:-"1 5 20"}
cd ~/rss/robosimstudio
[ $A = stage ] && export PYTHONPATH=${STAGEDIR:-$HOME/rss/fixes/f7c2/stageS}
ROBOSIMSTUDIO_SUPERDEX_THREADS=4 PROBE_STEPS="$S" timeout 3000 .venv/bin/python -P -c "import robosimstudio,sys;print('RSS',robosimstudio.__file__,flush=True);sys.argv=['p','$M'];exec(open('$HOME/rss/fixes/f7c2/stack/dl/probe.py').read())" 2>&1 | grep -E "RSS|after|n particles|shell '|Error|Traceback" | cut -c1-400
