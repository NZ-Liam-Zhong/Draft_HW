#!/bin/bash
# reauthor.sh FIXLIST.json NPAR: re-author the scenes whose facts got the cloth-kind fix; upload workflow/author.json
cd ~/rss/doab_level2gap
python3 -c "import json;print('\n'.join(json.load(open('$1'))))" > dev/reauthor_list.txt
cat dev/reauthor_list.txt | xargs -P ${2:-4} -I{} bash -c '
  s={}; g=$s/graph
  mkdir -p $g/pre_kindfix && cp $g/workflow.json $g/author.json $g/pre_kindfix/ 2>/dev/null
  ~/rss/isaac/bin/python.real ~/rss/isaac_doab/level2gap/author.py $g/facts.json $g > /dev/null 2>&1
  python3 -c "import json;a=json.load(open(\"$g/author.json\"));a[\"kind_fix\"]=True;json.dump(a,open(\"$g/author.json\",\"w\"),indent=1)"
  for f in workflow.json author.json; do gcloud storage cp -q $g/$f gs://rss-frozen1000-sync/level2gap/graphs/$s/$f; done
  echo "$s $(python3 -c "import json;print(json.load(open(\"$g/author.json\")).get(\"cost_usd\"))")"'
