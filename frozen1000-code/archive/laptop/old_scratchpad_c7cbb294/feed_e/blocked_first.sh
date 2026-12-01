#!/bin/bash
# E side: the 3 content-blocked clips go before a49865/a2d9ed in queue B: hide those two job files until the blocked
# ones have started, then put them back (same runner, same queue: no double take).
S=~/rss/sources; R=~/rss/results
L="egoinfinity__a49865cb4f894fdca772d8a26ce6c9ba egoinfinity__a2d9ed4881a4429b93dc8c141cea6a19"
B="egoinfinity__d36f1be5804145b081c2581117c527a6 egoinfinity__166308eb6c814cf5ac240ff20cc8b245 egoinfinity__GX011426_42c6b94cbb7d"
for s in $L; do [ -d $R/${s}__claude ] || mv -n $S/$s/job.json $S/$s/job.json.later; done
while true; do n=0; for s in $B; do [ -d $R/${s}__claude ] && n=$((n+1)); done; [ $n -ge 3 ] && break; sleep 20; done
for s in $L; do [ -e $S/$s/job.json.later ] && mv -n $S/$s/job.json.later $S/$s/job.json; done
echo "$(date -u +%FT%TZ) blocked started; restored $L"
