#!/bin/bash
# re-export the 4 false-wheel scenes with the support-wheel rule (pipe_dev ad40848e)
G=~/rss/fx7d/gx1415
for s in egoinfinity__31c2d44e8e734d34a73e0800b14708ac reka__0b49f28c-00a8-49e3-96a8-28704adacf1a__t0060 reka__87721617-f096-41f3-8f18-6fb3bb3f5327__t0106 egoinfinity__GX011603_c4c0e498b527; do
  nice -n 10 $G/exp.sh $G/pipe_dev $G/cmp/$s/twin $G/cmp/$s/exp_dev3; done
echo EXP4DONE
