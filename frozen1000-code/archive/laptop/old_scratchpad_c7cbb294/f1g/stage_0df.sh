cd ~/rss/fixes1c; d=openaoe__raw_019fe0df-be8a-411a-8aa7-429f12ce5295_seg_2__t0080; um=$(md5sum $d/acc_bundle/isaac/scene.usda | cut -c1-8)
cat > $d/FIX_1k.md <<EOF
$d: held closure check moved to Level 2; Level 1 trifold goal (fixer1k, 2026-11-13; coordinator ruling by the held-clause precedent).

Replaces the earlier staged "PASS (no edit needed)" FIX.md (2026-11-07 library re-export rest check). That note was stale: it predates the film re-export, and its own toolkit finding (a_set/b_set) is why the closure check used to read true at the start.

Check: distance(wallet.left_panel, wallet.photo_panel) < 0.04 m, hold 1 s (particle-set centroids). The clause is final_state[2], "The wallet's outer panels are folded together into a closed trifold; the clip ends while the operator still holds it." The task notes say the same: no hands-clear condition, because the clip ends with the wallet still held. It is a held clause. With the flat rest, the folded panels spring open (bend stiffness): fixer1i's trifold goals read 0.048 m (left-first) and 0.067 m (photo-first) at rest.
Change (staged_twin/task.json only; scene.py unchanged): the check is removed from success.checks and recorded, unchanged, in level2_checks_fixer2[held_closed] (to be certified at Level 2 by a hold op), with native_coverage_fixer2 noting the split. The keys and wording follow the 019ffb05 / fixer2i ed1e6e / addl2.py precedent. It is not dropped and not weakened.
Level 1: distance(protective_film, photo_insert) > 0.08, hold 1 s. Goal = fixer1i's trifold goal shape (fold1i.py, ORDER=lf: the left panel folds onto the middle first, then the photo panel and tab go on top, carrying the photo insert). It is an isometric fold of the exported wallet mesh, written as goal points only (wallet_points.npy), so the rest shape is untouched. Result: PASS 1/1, stable, film distance 0.251 m. Run standalone with level1.py on the ACCEPTED film re-export (out/$d/isaac, scene.usda md5 $um).
EOF
STAGE_INTO_EXISTING=1 ./stage_twin.sh $d $d/twin_l2 $d/l2k $d/l2k "held closure clause moved to Level 2 (held-clause precedent); L1 with trifold goal" $d/FIX_1k.md accept 2>&1 | grep -v "^Copying\|^ *$\|throughput"
gcloud storage cat gs://rss-frozen1000-sync/fixes_staged/$d/FIX.md | head -2
