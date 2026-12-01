#!/bin/bash
# on a VM: for each sid on stdin, pull film_reexport/out/<sid> (no textures/mp4) and print sha256 of isaac files + l1_patched json
W=$(mktemp -d); export CLOUDSDK_STORAGE_PROCESS_COUNT=1
one() { s=$1; W=$2; d=$W/$s; mkdir -p $d
  gcloud storage rsync -r -x '.*\.(png|jpg|mp4)$' gs://rss-frozen1000-sync/film_reexport/out/$s $d >/dev/null 2>&1 || { echo "ERR $s"; return; }
  (cd $d && find isaac -type f -exec sha256sum {} + | sed "s#^#H $s #")
  t=$(gcloud storage ls -l gs://rss-frozen1000-sync/film_reexport/out/$s/l1_patched/level1_result.json 2>/dev/null | awk 'NF==3{print $2}')
  echo "T $s $t"
  [ -f $d/l1_patched/level1_result.json ] && echo "J $s $(python3 -c "import json,sys;d=json.load(open(sys.argv[1]));print(json.dumps({'all_pass':d.get('all_pass',d.get('pass')),'n':len(d.get('checks',[])),'np':sum(1 for c in d.get('checks',[]) if c.get('pass'))}))" $d/l1_patched/level1_result.json)"
  rm -rf $d; }
export -f one
xargs -P 6 -I{} bash -c 'one {} '"$W"
rm -rf "${W:?}"
