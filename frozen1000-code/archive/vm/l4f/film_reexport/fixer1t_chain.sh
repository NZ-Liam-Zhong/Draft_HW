#!/bin/bash
S=openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2; B=gs://rss-frozen1000-sync/film_reexport; R=~/rss/film_reexport
for e in "RSS_FR_REST_BEND=auto" "RSS_FR_REST_BEND=flat RSS_SOFT_UNCAP=near" "RSS_FR_REST_BEND=auto RSS_SOFT_UNCAP=off"; do
  env FR_TWIN_URL=$B/fixer1q/$S/twin $e bash $R/tools/fr_one.sh $S 1 > /dev/null 2>&1
  python3 -c "import json;v=json.load(open(\"$R/out/$S/VERIFY.json\"));print(\"$e\",v[\"verdict\"],[k for k,x in v[\"criteria\"].items() if not x],v[\"rest\"][\"reexport\"],v[\"level1\"][\"reexport\"])" >> $R/fixer1t_chain.out
  python3 -c "import json,sys;sys.exit(0 if json.load(open(\"$R/out/$S/status.json\")).get(\"accepted\") else 1)" && break
done
echo CHAINDONE >> $R/fixer1t_chain.out
