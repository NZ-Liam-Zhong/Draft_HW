#!/bin/bash
C=~/rss/fixes/f7c/tools/chk_var.sh; S=~/rss/fixes/f7c/bundles/egoinfinity__bec580c84f284541a2bdf99997ce1c5b/isaac; O=~/rss/fixes/f7c/bec
$C $S $O base '{}'
$C $S $O rest '{"rest":"restShapeDefault"}'
$C $S $O sdx_flat '{"mat":{"youngsModulus":1e7,"poissonsRatio":0.38,"surfaceBendStiffness":2.164e6}}'
$C $S $O sdx_rest '{"rest":"restShapeDefault","mat":{"youngsModulus":1e7,"poissonsRatio":0.38,"surfaceBendStiffness":2.164e6}}'
echo BEC1_DONE
