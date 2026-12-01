import csv,json,re,collections,datetime as dt,sys
S='/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad'
D='/home/test/Desktop'
U='/mnt/nas/Finished_Scenes/Usable_Scenes_1278'
def utc(s):
    s=s.strip()
    if not s: return None
    try:
        s2=s.replace('Z','+00:00')
        if re.search(r'[+-]\d{4}$',s2): s2=s2[:-2]+':'+s2[-2:]
        t=dt.datetime.fromisoformat(s2)
        if t.tzinfo is None: t=t.replace(tzinfo=dt.timezone.utc)
        return t.astimezone(dt.timezone.utc)
    except Exception: return None
st=[x for x in csv.DictReader(open(f'{D}/frozen1000_L1_STATUS.csv')) if x['l1_verdict']=='NOT_VALID']
paths={x['frozen_id']:x for x in csv.DictReader(open(f'{U}/FROZEN1000_PATHS.csv'))}
fq=collections.defaultdict(list)
for i,x in enumerate(csv.DictReader(open(f'{D}/frozen1000_fix_queue.csv'))): x['_line']=i+2; fq[x['id']].append(x)
rr=collections.defaultdict(list)
for x in csv.DictReader(open(f'{D}/doability_l1_rerun_20261113_results.csv')): rr[x['frozen_id']].append(x)
rl=collections.defaultdict(list)
for line in open(f'{U}/RELEASE_LOG.tsv').read().splitlines()[1:]:
    p=line.split('\t')
    if len(p)<3: continue
    rl[p[1]].append((utc(p[0]),p[2],p[3] if len(p)>3 else ''))
mk=collections.defaultdict(dict)
for line in open(f'{S}/nv161/staged_markers.txt'):
    t,path=line.split(); d,f=path.split('/',1); mk[d][f]=t
inj=[l.rstrip('\n').split('\t') for l in open(f'{S}/l1rs/inject.tsv') if l.strip()]
orch=json.load(open(f'{S}/l1rs/orch_state.json'))
hr=list(csv.DictReader(open(f'{D}/frozen1000_HUMAN_REVIEW.csv')))
out=[]
for x in st:
    fid=x['id']; p=paths.get(fid,{}); sid=p.get('scene_id') or x['nas_path'].rstrip('/').split('/')[-1]
    names={sid, x['nas_path'].rstrip('/').split('/')[-1]}
    rec=dict(id=fid,sid=sid,names=sorted(names),fc=x['failure_class'],fd=x['failure_detail'][:300],run=x['l1_run_utc'],src=x['l1_source'][:80],stale=x['stale'],sr=x.get('stale_reason','')[:200],owner=x['owner_now'],na=x['next_action'][:200],in_usable=x['in_usable'],ver=x['scene_version'][:80])
    rec['fq']=[(q['_line'],q['family'],q['failure_class'],q['failure_detail'][:160],q['claimed_by'][:160]) for q in fq.get(fid,[])]
    rec['rr']=[(r['finished'],r['verdict'],r['toolkit_suspect'],r['corrected_verdict'],r['scene'],r['rerun_reason'][:100],r['doability_l1_first_line'][:120]) for r in rr.get(fid,[])]
    rec['rl']=[(str(t),ft,fc[:80]) for n in names for (t,ft,fc) in rl.get(n,[])]
    # also core-id matches in RELEASE_LOG
    rec['rl_core']=[(k,str(t),ft) for k,v in rl.items() if fid in k and k not in names for (t,ft,fc) in v]
    rec['staged']={d:v for d,v in mk.items() if fid in d or any(d.startswith(n) for n in names)}
    rec['inj']=[(i+1,r[0],r[1][:120] if len(r)>1 else '') for i,r in enumerate(inj) if fid in r[0] or r[0] in names]
    rec['want']=[k for k in orch['want'] if fid in k]; rec['runq']=[k for k in orch['run'] if fid in k]
    rec['hr']=[(h['added_utc'],h['category'],h['status'][:100],h['question'][:150]) for h in hr if fid in h['scene_id']]
    out.append(rec)
json.dump(out,open(f'{S}/nv161/joined.json','w'),indent=1,default=str)
print(len(out))
