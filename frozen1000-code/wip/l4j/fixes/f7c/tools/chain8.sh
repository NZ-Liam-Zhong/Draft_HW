#!/bin/bash
export DOAB=$HOME/rss/fixes/f7c/doab_hull
T=~/rss/fixes/f7c/tools/pack_var.sh
FX='"iters":64,"rest":"restShapeDefault","mat":{"youngsModulus":2e8,"poissonsRatio":0.4,"surfaceBendStiffness":4.72e7}'
$T fix_hull_r2 "{\"film\":\"bag_\",$FX}"
$T fix_cim4_hull "{\"film\":\"bag_\",$FX,\"fattrs\":{\"physxDeformableBody:collisionIterationMultiplier\":[\"uint\",4]}}"
DOAB=$HOME/rss/isaac_doab $T fix_obb "{\"film\":\"bag_\",$FX}"
echo CHAIN8_DONE
