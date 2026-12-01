#!/bin/bash
T=~/rss/fixes/f7c/tools/l1_var.sh; S=egoinfinity__bec580c84f284541a2bdf99997ce1c5b
$T $S new new_rep '{}'
$T $S new new_flat '{"rest":"flat"}'
$T $S new new_it16 '{"iters":16}'
$T $S old old_rep '{}'
echo BEC2_DONE
