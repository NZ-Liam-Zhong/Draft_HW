#!/bin/bash
# kitprep.sh <stagedir_basename>: goal inputs from fixes_staged -> work/kit3/in/<b>/goal/ ; twin -> runs/<sid>/twin_fix
b=$1; sid=${b%__tri2}; D=/home/test/rss/agents/tri2; I=$D/work/kit3/in/$b; mkdir -p $I/goal
for f in $(gsutil ls gs://rss-frozen1000-sync/fixes_staged/$b/ | grep -v '/$' | grep -v -e '/VERIFY.json' -e '/DIFF.patch' -e '/FIX.md' -e '/ACCEPTED' -e 'check_ops.json' -e '\.py$' -e 'prev_kit'); do gsutil -q cp $f $I/goal/; done
echo "$b twin_fix=$(ls -d $D/runs/$sid/twin_fix 2>/dev/null) goal=$(ls $I/goal | tr '\n' ' ')"
