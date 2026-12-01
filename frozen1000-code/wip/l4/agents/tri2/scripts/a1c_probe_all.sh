#!/bin/bash
# a1c_probe_all.sh <list>: probe each twin (work/a1c/tw/<sid>) -> work/a1c/probe/<sid>.txt, P3
cd ~/rss/agents/tri2/work/a1c
cat "$1" | xargs -P3 -I{} sh -c '[ -s probe/{}.txt ] && grep -q A1C_DONE probe/{}.txt && exit 0; cd tw/{} && OMP_NUM_THREADS=2 ROBOSIMSTUDIO_SUPERDEX_THREADS=2 timeout 1200 nice ~/rss/robosimstudio/.venv/bin/python ~/rss/agents/tri2/scripts/a1c_probe.py . > ../../probe/{}.txt 2>&1'
touch probe_all.done
