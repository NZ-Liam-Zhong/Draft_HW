#!/bin/bash
# local repro of pool export env: penv.sh ARM TAG
A=$1; T=$2; R=$HOME/rss/robosimstudio; X=$HOME/rss/rss_real2sim_pipeline; D=$HOME/rss/fixes/f7c/fbreg/dbg26
SP=""; [ $A = new ] && SP=$HOME/rss/fixes/f7c/rssfb/stage:
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y PXR_WORK_THREAD_LIMIT=1 ROBOSIMSTUDIO_SUPERDEX_THREADS=4
cd $R && PYTHONPATH=$SP$X:$R timeout 2400 .venv/bin/python -m rss_isaac_export $D/pooltwin/twin --out $D/pe_$T --settle 100 > $D/pe_$T.log 2>&1
echo "$T rc=$? conv=$(grep -c "didn't converge" $D/pe_$T.log) expl=$(grep -c 'Solution explosion' $D/pe_$T.log)" >> $D/pe.out
