#!/bin/bash
# scan58.sh: per notvalid58 row: ACCEPTED staged dirs, staged goal md5 vs last re-score goal md5, L1 time vs release time
B=gs://rss-frozen1000-sync; cd ~/rss/agents/tri2/work/nv58
awk -F'\t' 'NR>1{n=split($2,a,"/"); print $1"\t"a[n]"\t"$3"\t"$7}' nv.tsv | while IFS=$'\t' read id base cls asg; do
  lg=$(gsutil cat $B/from_gcp/doability_level1/$base/doability/goal.json 2>/dev/null | md5sum | cut -c1-8)
  lt=$(gsutil ls -l $B/from_gcp/doability_level1/$base/doability/level1/level1_result.json 2>/dev/null | awk 'NR==1{print $2}')
  rt=$(gsutil ls -l $B/to_gcp/doability/$base/isaac/scene.usda $B/to_gcp/doability/$base/scene.usda 2>/dev/null | awk '$2~/Z/{print $2}' | head -1)
  out=""
  for d in $(grep -E "/${base}(__[a-z0-9]+)?/$" fs.txt | sed 's|.*/fixes_staged/||;s|/$||'); do
    gsutil -q stat $B/fixes_staged/$d/ACCEPTED 2>/dev/null || continue
    gm=$(gsutil cat $B/fixes_staged/$d/goal_used.json 2>/dev/null | md5sum | cut -c1-8)
    out="$out $d:goal=$gm"
  done
  echo -e "$id\t$cls\t$asg\tlastL1=$lt\trel=$rt\tlastgoal=$lg\t$out"
done > scan58.tsv
