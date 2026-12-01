#!/bin/bash
# chain2: CircuitBreaker dev2 (floating-root wheel fix) + base level1 repeat; GX011415 dev_roll2 re-check.
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
G=~/rss/fx7d/gx1415; L1=~/rss/isaac_doab/level1.py
C=$G/cmp/holoassist__R205-11Nov-CircuitBreaker
$G/exp.sh $G/pipe_dev $C/twin $C/exp_dev2
for v in dev2:exp_dev2 base_r2:exp_base dev_r2:exp_dev; do o=${v%%:*}; b=${v#*:}
  timeout 3600 ~/rss/isaac/bin/python $L1 --bundle $C/$b --twin $C/twin --goal $C/goal.json --out $C/l1_$o > $C/l1_$o.log 2>&1; echo "rc=$?" >> $C/l1_$o.log; done
$G/exp.sh $G/pipe_dev $G/twin_roll $G/exp/dev_roll2
timeout 3600 ~/rss/isaac/bin/python $L1 --bundle $G/exp/dev_roll2 --twin $G/twin_roll --goal ~/rss/fx7d/census/goal/egoinfinity__GX011415_6e6b451c4f07/doability/goal.json --out $G/l1/dev_roll2 > $G/l1/dev_roll2.log 2>&1; echo "rc=$?" >> $G/l1/dev_roll2.log
echo CHAIN2DONE
