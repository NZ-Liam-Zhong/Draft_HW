#!/bin/bash
T=~/rss/fixes/f7c/tools/pack_var.sh
$T it128 '{"film":"bag_","iters":128}'
$T it255 '{"film":"bag_","iters":255}'
$T sdx2 '{"film":"bag_","mat":{"youngsModulus":2e8,"poissonsRatio":0.4,"surfaceBendStiffness":4.4e7}}'
$T sdx2it128 '{"film":"bag_","iters":128,"mat":{"youngsModulus":2e8,"poissonsRatio":0.4,"surfaceBendStiffness":4.4e7}}'
$T it128cim4 '{"film":"bag_","iters":128,"fattrs":{"physxDeformableBody:collisionIterationMultiplier":["uint",4]}}'
echo CHAIN3_DONE
