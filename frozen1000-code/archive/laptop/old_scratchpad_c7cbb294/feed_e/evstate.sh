#!/bin/bash
# host side: state of each eval rebuild id given on stdin: started|on_E|blocked|blocked_on_E|hold|released|absent
# (a results/<id>__blocked marker of an Azure content-filter block is not a start)
S=~/rss/sources; R=~/rss/results
while read -r s; do [ -n "$s" ] || continue
  st=""
  for d in $R/${s}__*; do [ -e "$d" ] || continue; [ "${d##*__}" = blocked ] && continue; st=started; done
  if [ -n "$st" ]; then :
  elif [ -e $S/$s/job.json.on_E ]; then st=on_E
  elif [ -e $S/$s/job.json.blocked ] && [ -e $S/$s/sent_to_E ]; then st=blocked_on_E
  elif [ -e $S/$s/job.json.blocked ]; then st=blocked
  elif [ -e $S/$s/job.json.hold ]; then st=hold
  elif [ -e $S/$s/job.json ]; then st=released
  else st=absent; fi
  echo "$s $st"
done
