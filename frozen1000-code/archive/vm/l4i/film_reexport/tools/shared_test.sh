#!/bin/bash
# shared_test.sh <sid>...: export with the CURRENT shared (unpatched) exporter + isaac_check + saved-goal L1 (variant_l1.sh
# label shared_now). Separates film-patch regressions from drift between the shipped export and today's library/exporter.
export DOAB_POSE_MAP_TIMEOUT_S=600
for S in "$@"; do bash ~/rss/film_reexport/tools/variant_l1.sh $S shared_now shared | tail -1 | sed "s/^/$S /" >> ~/rss/film_reexport/shared_test.out; done
echo LANEDONE >> ~/rss/film_reexport/shared_test.out
