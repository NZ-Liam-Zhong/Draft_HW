#!/bin/bash
# f7e: band pre-strain failing-then-passing test: old (live usd_export) vs new (c1de380f) re-export + measure_start
cd ~/rss/fixes; C=f7e/band/bt/cmp
for v in old new; do
  [ -f $C/$v.done ] && continue
  rm -rf $C/$v; mkdir -p $C/$v/shipped $C/$v/staged
  cp -a f7e/band/bt/twin $C/$v/staged/twin; cp -a f7e/band/bt/twin $C/$v/shipped/twin
  if [ $v = new ]; then export FIX_PYPATH=$HOME/rss/fixes/f7e/band/bandproto; else unset FIX_PYPATH; fi
  nice -n 5 python3 f7e/laptop_fx7e/band/fixv.py run $C/$v after --reexport > $C/$v.out 2>&1
  touch $C/$v.done
done
echo BTDONE
