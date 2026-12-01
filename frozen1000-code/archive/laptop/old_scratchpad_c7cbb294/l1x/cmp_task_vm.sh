# stdin: sids. For each with a work dir here: canonical md5 of package (bucket to_gcp) vs reconverted task_rss.json/doab_info.json
while read s; do
  w=~/rss/l1eval/work/$s/pkg/doab; [ -f $w/task_rss.json ] || continue
  t=$(mktemp -d)
  for n in task_rss.json doab_info.json; do gcloud storage cp gs://rss-frozen1000-sync/to_gcp/doability/$s/doab/$n $t/$n >/dev/null 2>&1; done
  python3 - "$s" "$t" "$w" <<'P'
import json,sys,hashlib,os
s,t,w=sys.argv[1:]
def c(p):
    if not os.path.exists(p): return 'NONE'
    try: return hashlib.md5(json.dumps(json.load(open(p)),sort_keys=True).encode()).hexdigest()[:8]
    except Exception: return 'BAD'
def chk(p):
    try: return hashlib.md5(json.dumps(json.load(open(p))['success']['checks'],sort_keys=True).encode()).hexdigest()[:8]
    except Exception: return 'NONE'
print('\t'.join([s,'pkg_task='+c(t+'/task_rss.json'),'run_task='+c(w+'/task_rss.json'),'pkg_checks='+chk(t+'/task_rss.json'),'run_checks='+chk(w+'/task_rss.json'),'pkg_info='+c(t+'/doab_info.json'),'run_info='+c(w+'/doab_info.json')]))
P
  rm -rf "${t:?}"
done
