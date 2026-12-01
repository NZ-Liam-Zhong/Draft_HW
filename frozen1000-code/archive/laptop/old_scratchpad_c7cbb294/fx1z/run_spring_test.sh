#!/bin/bash
# run_spring_test.sh: when cmp3 GX011187 is done, the button test on new2 (screw candidate, no spring) and new3 (+spring)
export OMNI_KIT_ACCEPT_EULA=YES; C=~/rss/fixes/f1z/cmp3/egoinfinity__GX011187_3a3f68cfc2e6
until [ -f $C/done ]; do sleep 60; done
for v in new2 new3; do
  timeout 900 nice -n 5 ~/rss/isaac/bin/python ~/rss/fixes/f1z/spring_button_test.py --bundle $C/$v/staged/isaac --joints minute_button,start_button > ~/rss/fixes/f1z/spring_test_$v.log 2>&1
  echo "$v $(grep -h SPRING_BUTTON_TEST ~/rss/fixes/f1z/spring_test_$v.log || tail -3 ~/rss/fixes/f1z/spring_test_$v.log)"
done; echo SPDONE
