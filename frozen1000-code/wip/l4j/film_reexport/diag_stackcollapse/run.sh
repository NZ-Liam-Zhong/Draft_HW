cd ~/rss/film_reexport; D=diag_stackcollapse
cat $D/list.txt | xargs -P4 -L1 sh -c 'sid=$(echo $1 | cut -d/ -f2); timeout 600 ~/rss/isaac/bin/python diag_stackcollapse/scan.py $1 "$0:$sid" 2>/dev/null | grep -v Warn' > $D/result.tsv
echo DONE >> $D/run.done
