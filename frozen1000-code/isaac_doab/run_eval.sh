#!/bin/bash
# run_eval.sh <toolkit dir> <scene> [goal.json]: an Isaac-native eval package from the bucket: measure_start (+ level1)
TK=$1; s=$2; G=$3; R=~/rss/doab_eval_pkgs/$s
export OMNI_KIT_ACCEPT_EULA=YES
mkdir -p $R; gcloud storage rsync -r gs://rss-frozen1000-sync/to_gcp/doability/$s $R -q -x "^previews/" >/dev/null 2>&1
mkdir -p $R/doab_out
~/rss/isaac/bin/python $TK/measure_start.py --bundle $R --task $R/doab/task_rss.json --info $R/doab/doab_info.json --out $R/doab_out > $R/doab_out/start.log 2>&1
[ -n "$G" ] && ~/rss/isaac/bin/python $TK/level1.py --bundle $R --task $R/doab/task_rss.json --info $R/doab/doab_info.json --goal $G --out $R/doab_out > $R/doab_out/l1.log 2>&1
echo done > $R/doab_out/done
