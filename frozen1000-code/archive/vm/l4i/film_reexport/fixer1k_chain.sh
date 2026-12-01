#!/bin/bash
S=egoinfinity__91ab9c2539bd46ebaf0843b5df371dbd; B=gs://rss-frozen1000-sync/film_reexport; R=~/rss/film_reexport
acc() { python3 -c "import json;print(1 if json.load(open(\"$R/out/$S/status.json\")).get(\"accepted\") else 0)" 2>/dev/null; }
for e in "RSS_SOFT_UNCAP=near" "RSS_SOFT_PILE_MIN=2" "RSS_SOFT_CAP=0.5" "RSS_SOFT_UNCAP=off"; do
  env FR_TWIN_URL=$B/fixer1k/$S/twin RSS_FR_REST_BEND=flat $e bash $R/tools/fr_one.sh $S 1 > /dev/null 2>&1
  python3 -c "import json;v=json.load(open(\"$R/out/$S/VERIFY.json\"));print(\"$e\",v[\"verdict\"],[k for k,x in v[\"criteria\"].items() if not x],v[\"rest\"][\"reexport\"],v.get(\"bag_drop_test\",{}).get(\"reexport\"),v.get(\"missing_files\"))" >> $R/fixer1k_chain.out
  [ "$(acc)" = 1 ] && break
done
echo CHAINDONE >> $R/fixer1k_chain.out
