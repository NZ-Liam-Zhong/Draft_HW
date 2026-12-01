# scans every bucket out/<sid>/isaac/scene.usda (download to /tmp, scan, delete). Output result_bucket.tsv.
cd ~/rss/film_reexport; D=diag_stackcollapse; mkdir -p /tmp/stackscan
cat $D/bucket_all.txt | xargs -P3 -I{} sh -c 'u={}; sid=$(echo $u | awk -F/ "{print \$(NF-2)}"); f=/tmp/stackscan/$sid.usda; gsutil -q cp $u $f && timeout 600 ~/rss/isaac/bin/python diag_stackcollapse/scan.py $f "out:$sid" 2>/dev/null | grep -v Warn; rm -f $f' > $D/result_bucket.tsv
echo DONE > $D/run_bucket.done
