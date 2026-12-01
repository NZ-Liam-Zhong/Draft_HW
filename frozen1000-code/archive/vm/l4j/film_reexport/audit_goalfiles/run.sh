#!/bin/bash
# audit: which bucket out/<sid>/ bundles have an L1 run whose goal point files were missing (FileNotFoundError in deformable_points)
B=gs://rss-frozen1000-sync/film_reexport; D=~/rss/film_reexport/audit_goalfiles
gsutil ls -d $B/out/*/ | awk -F/ '{print $(NF-1)}' > $D/sids.txt
cat $D/sids.txt | xargs -P8 -I{} sh -c 'for v in base patched; do r=$(gsutil cat '$B'/out/{}/l1_$v/level1_result.json 2>/dev/null | grep -c "deformable_points [^\"]*: FileNotFoundError"); echo "{}	$v	$r"; done' > $D/result.tsv
echo done $(date -u +%FT%TZ) >> $D/result.tsv.done
