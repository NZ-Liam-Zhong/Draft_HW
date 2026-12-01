import csv,subprocess,hashlib,os,sys
from concurrent.futures import ThreadPoolExecutor
L='/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/l1rs/lastgoal_map.tsv'
rows={r['sid']:r for r in csv.DictReader(open(L),delimiter='\t')}
rel={}
for l in open('rel.tsv'):
    p=l.rstrip('\n').split('\t'); rel[p[0]]=p[1]
ids=[l.strip() for l in open('/tmp/ng_ids.txt')]
def md5(p): return hashlib.md5(open(p,'rb').read()).hexdigest()
def work(s):
    r=rows.get(s); url=(r or {}).get('goal_url','')
    src=None; why=''
    if url:
        src=url
    else:
        # fallback: doability goal.json
        u=f'gs://rss-frozen1000-sync/from_gcp/doability_level1/{s}/doability/goal.json'
        if subprocess.run(['gcloud','storage','ls',u],capture_output=True).returncode==0: src=u; why='fallback-unverified'
    if not src: return s,'NONE','','',rel.get(s,''),'no goal anywhere'
    d=f'goals/{s}'; os.makedirs(d,exist_ok=True)
    base=src.rsplit('/',1)[0]
    subprocess.run(['gcloud','storage','cp',src,d+'/goal.json'],capture_output=True)
    names=(r or {}).get('npy_files','').replace(',',' ').split()
    for n in names: subprocess.run(['gcloud','storage','cp',base+'/'+n,d+'/'+n],capture_output=True)
    if not os.path.exists(d+'/goal.json'): return s,'FAILED',src,'',rel.get(s,''),'download failed'
    st=(r or {}).get('status',''); ok=(r or {}).get('bundle_md5_matched',''); v=(r or {}).get('run_verdict','')
    note=why or f"{st};bundle_matched={ok};{v};npy={','.join(names)}"
    return s,(r or {}).get('source_kind','')+':'+src.split('rss-frozen1000-sync/')[1],src,md5(d+'/goal.json'),rel.get(s,''),note
with ThreadPoolExecutor(3) as ex: res=list(ex.map(work,ids))
nb=[l.strip() for l in open('/tmp/nb_ids.txt')]
with open('goal_map_v3.tsv','w') as f:
    f.write('sid\tgoal_source\tgoal_md5\tbundle_md5\tnote\n')
    for s,k,src,m,b,n in res: f.write(f'{s}\t{src.split("rss-frozen1000-sync/")[-1] or k}\t{m}\t{b}\t{n}\n')
    for s in nb: f.write(f'{s}\tNO_BUNDLE\t\t{rel.get(s,"")}\tno bundle anywhere\n')
