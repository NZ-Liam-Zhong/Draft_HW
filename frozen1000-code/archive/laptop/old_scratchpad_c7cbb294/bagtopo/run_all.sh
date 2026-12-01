#!/bin/bash
# topology of the bag-like sheets of the 57 film_into scenes, from the shipped exports (NAS read-only, known paths)
while IFS=$'\t' read -r S P N K; do
  f=$P/isaac/scene.usda; [ -f "$f" ] || { echo "{\"scene\": \"$S\", \"error\": \"no scene.usda\"}"; continue; }
  nice -n 10 python3 topo.py "$f" 2>&1 | sed "s/^{/{\"scene\": \"$S\", /"
done < baglike.tsv > topo.jsonl
echo DONE >> topo.jsonl
