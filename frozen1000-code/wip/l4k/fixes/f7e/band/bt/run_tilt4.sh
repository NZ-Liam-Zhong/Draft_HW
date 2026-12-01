#!/bin/bash
# old vs new flat-table band test: export (fixv) then gravity-tilt ramp probe
cd ~/rss/fixes; C=f7e/band/bt/cmp
for v in ${VS:-old new}; do rm -f $C/$v/tilt.json
  if [ ! -f $C/$v.done ]; then
    rm -rf $C/$v; mkdir -p $C/$v/shipped $C/$v/staged
    cp -a f7e/band/bt/twin $C/$v/staged/twin; cp -a f7e/band/bt/twin $C/$v/shipped/twin
    if [ $v != old ]; then export FIX_PYPATH=$HOME/rss/fixes/f7e/band/bandproto4; else unset FIX_PYPATH; fi
    nice -n 5 python3 f7e/laptop_fx7e/band/fixv.py run $C/$v after --reexport > $C/$v.out 2>&1
    touch $C/$v.done
  fi
  OMNI_KIT_ACCEPT_EULA=YES nice -n 5 ~/rss/isaac/bin/python f7e/band/bt/tools/tilt_probe.py $C/$v/staged/isaac/scene.usda $C/$v/tilt${TAG}.json $TILTARGS > $C/$v.tilt.out 2>&1
  grep RESULT $C/$v.tilt.out | cut -c1-600
done
echo TILTDONE
