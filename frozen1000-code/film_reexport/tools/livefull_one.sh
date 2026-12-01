#!/bin/bash
# livefull_one.sh <sid> <prio>: final batch for scenes marked LIVE "COSMETIC deferred": full live_one.sh run without the cosmetic pre-check
FR_LIVE_FULL=1 exec bash ~/rss/film_reexport/tools/live_one.sh "$@"
