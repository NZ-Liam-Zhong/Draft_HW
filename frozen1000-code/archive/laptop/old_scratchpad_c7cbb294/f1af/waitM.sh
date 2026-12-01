for i in $(seq 120); do
 o=$(ssh -o BatchMode=yes -o ConnectTimeout=20 rss-fix-l4h.asia-southeast1-c.domino-514406 'md5sum ~/rss/isaac_doab/level1.py ~/rss/isaac_doab/doab_eval.py | cut -c1-8 | tr "\n" " "; gcloud storage hash --hex gs://rss-frozen1000-sync/film_reexport/fixer1af/egoinfinity__bec580c84f284541a2bdf99997ce1c5b/isaac/scene.usda 2>/dev/null | grep -o "md5_hash.*" | cut -c11-18' 2>/dev/null)
 case "$o" in *471fbd16*55662132*94408acd*) sleep 60;; "") sleep 60;; *) echo "CHANGE $o"; exit 0;; esac
done; echo TIMEOUT
