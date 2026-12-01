#!/bin/bash
B=$1; D=~/rss/agents/tri2/runs/$B; cd $D || exit 1
if [ ! -f isaac_fr/scene.usda ]; then mkdir -p isaac_fr; gsutil -m -q cp -r "gs://rss-frozen1000-sync/film_reexport/out/$B/isaac/*" isaac_fr/ 2>&1 | tail -1; fi
[ -d isaac/textures ] && [ ! -e isaac_fr/textures ] && ln -s ../isaac/textures isaac_fr/textures
echo "$B fr $(ls isaac_fr | wc -l) $(du -sh isaac_fr | cut -f1)"
