#!/bin/bash
T=~/rss/fixes/f7c/tools/pack_var.sh
$T upd0 '{"film":"bag_","fattrs":{"physxDeformableBody:collisionPairUpdateFrequency":["uint",0]}}'
$T upd4 '{"film":"bag_","fattrs":{"physxDeformableBody:collisionPairUpdateFrequency":["uint",4]}}'
$T cim4 '{"film":"bag_","fattrs":{"physxDeformableBody:collisionIterationMultiplier":["uint",4]}}'
$T sccd '{"film":"bag_","fattrs":{"physxDeformableBody:enableSpeculativeCCD":["bool",1]}}'
$T upd16cim4 '{"film":"bag_","fattrs":{"physxDeformableBody:collisionPairUpdateFrequency":["uint",16],"physxDeformableBody:collisionIterationMultiplier":["uint",4]}}'
echo CHAIN2_DONE
