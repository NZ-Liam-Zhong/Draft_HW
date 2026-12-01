#!/bin/bash
D=/home/rss/rss/dev/latch; cd $D/lib
run() { CUDA_VISIBLE_DEVICES=$2 OMNI_KIT_ACCEPT_EULA=YES timeout 600 ~/rss/isaac/bin/python $D/tests/isaac_latch_test.py $D/out/$1/isaac_latch $3 --gpu 0 "${@:4}" > $D/out/$1/isaac_latch.logs/isaac_latch_test.log 2>&1; }
run egoinfinity__2e22c742133f4828a66e53838d0c9179 0 printer_power --at 0,0.007,0.0028 &
run egoinfinity__Video_19ca7eaac0d2 1 printer_sleep &
run egoinfinity__9b910aa3bfdd482faac19d53429aa36a 2 printer_state --key2 sleep_key &
wait
for s in egoinfinity__2e22c742133f4828a66e53838d0c9179 egoinfinity__Video_19ca7eaac0d2 egoinfinity__9b910aa3bfdd482faac19d53429aa36a; do echo "## $s"; grep -a "^PASS\|^FAIL\|all_ok\|Error:" $D/out/$s/isaac_latch.logs/isaac_latch_test.log | grep -v "\[Error\]" | cut -c1-700; done
