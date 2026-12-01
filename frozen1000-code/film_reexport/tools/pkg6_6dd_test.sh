#!/bin/bash
# waits for l4j live children (2161565 GX011507, 2977352 b0d62d1d) to exit, then tests 6dd5c6df twin fix (packed_film = film) -> verify_test only
cd ~/rss/film_reexport; B=gs://rss-frozen1000-sync/film_reexport; S=egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382
while kill -0 2161565 2>/dev/null || kill -0 2977352 2>/dev/null; do sleep 120; done
echo "$(date -u +%TZ) start"; gsutil -q -m rm -r $B/verify_test/$S/ 2>/dev/null; [ -d src/$S ] && mv src/$S src_prev_pkg6_$S.local
FR_TWIN_URL=$B/test_twins/$S/twin bash tools/fr_scene_test.sh $S 4 > logs/pkg6_$S.out 2>&1
gsutil -q stat $B/verify_test/$S/ACCEPTED && echo "$(date -u +%TZ) ACCEPTED (verify_test; publish after DECISION)" || echo "$(date -u +%TZ) NOT ACCEPTED"
