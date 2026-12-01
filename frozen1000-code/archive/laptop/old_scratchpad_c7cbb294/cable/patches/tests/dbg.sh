#!/bin/bash
# dbg.sh <phys> <attach> <pose> <twin>: run dbg_mj.py as rss on GPU 0
D=/home/rss/rss/dev/cable; export CABLE_PHYS=$1 CABLE_ATTACH=$2 CABLE_POSE=$3
GPU=${GPU:-0} TMO=600 $D/run.sh $D/tests/dbg_mj.py $4 2>&1 | grep -v -E "^Module|CoACD|Warning|warn|####|PXR_WORK|Warp |CUDA Tool|Devices|cpu\"|cuda:|Kernel cache|cache/warp"
