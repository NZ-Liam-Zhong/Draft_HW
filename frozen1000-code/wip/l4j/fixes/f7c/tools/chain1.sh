#!/bin/bash
T=~/rss/fixes/f7c/tools/pack_var.sh
$T ro05 '{"film":"bag_","ro":5e-4,"co":2e-3}'
$T it64 '{"film":"bag_","iters":64}'
$T ringco3 '{"body":"ring_","body_co":3e-3,"body_ro":0}'
$T sdx '{"film":"bag_","mat":{"youngsModulus":2e8,"poissonsRatio":0.4,"surfaceBendStiffness":6.6e7}}'
$T co4 '{"film":"bag_","co":4e-3}'
$T ringccd '{"body":"ring_","body_ccd":true}'
echo CHAIN1_DONE
