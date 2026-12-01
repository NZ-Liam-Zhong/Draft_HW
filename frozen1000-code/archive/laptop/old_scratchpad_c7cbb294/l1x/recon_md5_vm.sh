cd ~/rss/l1eval/work 2>/dev/null || exit 0
for s in *; do d=$s/pkg/doab; [ -f $d/task_rss.json ] || continue
python3 - "$s" "$d" "$(stat -c %Y $d/task_rss.json)" <<'P'
import json,sys,hashlib,os
s,d,t=sys.argv[1:]
def c(p,k=None):
    try:
        j=json.load(open(p)); j=j['success']['checks'] if k else j
        return hashlib.md5(json.dumps(j,sort_keys=True).encode()).hexdigest()[:8]
    except Exception: return 'NONE'
r=json.load(open(s+'/result.json')) if os.path.exists(s+'/result.json') else {}
print('\t'.join([s,c(d+'/task_rss.json'),c(d+'/task_rss.json',1),c(d+'/doab_info.json'),t,r.get('started',''),r.get('verdict_line','')[:60]]))
P
done
