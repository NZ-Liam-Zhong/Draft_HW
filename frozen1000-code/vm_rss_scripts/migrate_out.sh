#!/bin/bash
# migrate_out.sh LEVEL SCENE...: stop each scene's session on this VM and upload its folders to the bucket.
L=$1; shift; T=~/rss/robosimstudio/examples/live/twins
for s in "$@"; do
  for p in $(pgrep -f "dq.py $s "); do kill $p 2>/dev/null; done
  for p in $(pgrep -u $USER -f "python|node|claude|bash"); do
    [ "$p" = "$$" ] && continue
    c=$(readlink /proc/$p/cwd 2>/dev/null); case "$c" in $T/${s}__$L*) kill $p 2>/dev/null;; esac
  done
  sleep 3
  tar czf /tmp/mig_${s}_$L.tgz -C ~/rss robosimstudio/examples/live/twins/${s}__$L robosimstudio/examples/live/twins/${s}__isaac doab_$L/$s 2>/dev/null
  gcloud storage cp -q /tmp/mig_${s}_$L.tgz gs://rss-frozen1000-sync/migrate/ && echo "out $s $L $(du -h /tmp/mig_${s}_$L.tgz | cut -f1)"
  mkdir -p ~/rss/migrated_out && mv $T/${s}__$L ~/rss/migrated_out/ 2>/dev/null; rm -f /tmp/mig_${s}_$L.tgz
  mkdir -p ~/rss/doab_$L/$s && echo '{"verdict_line": "MIGRATED to another VM", "held": false, "migrated": true}' > ~/rss/doab_$L/$s/result.json
done
