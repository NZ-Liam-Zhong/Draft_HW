#!/bin/bash
# fixer 7e probe lane: run1.sh TAG args...
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
cd ~/rss/fixes/f7e; T=$1; shift
timeout 1500 ~/rss/isaac/bin/python soft_stack_probe.py "$@" > out_$T.log 2>&1; echo rc=$? >> out_$T.log
