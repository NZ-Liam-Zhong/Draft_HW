import csv,json,glob,os,re,collections
H=os.path.expanduser('~/Desktop/'); N='/mnt/nas/Finished_Scenes/Usable_Scenes_1278/'
S='/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/'
B=S+'bucket/l1/'
PRE=('eval_1','eval_2','eval_3','eval_4','egoinfinity','caryx','openaoe','reka','holoassist','eval','eval (removed from NAS)')
def core(s):
  s=s.rstrip('/').split('/')[-1]; s=re.sub(r'__film$','',s); s=re.sub(r'\.pre_fix.*$','',s)
  parts=s.split('__')
  while len(parts)>1 and parts[0] in PRE: parts=parts[1:]
  return '__'.join(parts)
ids=json.load(open(H+'counted.json'))['counted']
P={r['frozen_id']:r for r in csv.DictReader(open(N+'FROZEN1000_PATHS.csv'))}
REL=list(csv.DictReader(open(N+'RELEASE_LOG.tsv'),delimiter='\t'))
DESK=[]
for f in ['doability_l1_flagged389_results.csv','doability_l1_rest_results.csv']:
  for r in csv.DictReader(open(H+f)): r['_f']=f; DESK.append(r)
FLIPS=list(csv.DictReader(open(H+'frozen1000_L1_flips_20261113.csv')))
TRI=list(csv.DictReader(open(H+'frozen1000_eval_triage.csv')))
FIX=list(csv.DictReader(open(H+'frozen1000_fixes_status.csv')))
FILM=list(csv.DictReader(open(H+'frozen1000_film_reexport_status.csv')))
HR=list(csv.DictReader(open(H+'frozen1000_HUMAN_REVIEW.csv')))
# bucket listing times
LS={}
for line in open(S+'l1_ls.txt'):
  p=line.split()
  if len(p)==3 and p[2].startswith('gs://'): LS[p[2].replace('gs://rss-frozen1000-sync/from_gcp/doability_level1/','')]=p[1]
BRES={}
for f in glob.glob(B+'*/result.json'):
  sid=f.split('/')[-2]
  try: BRES[sid]=json.load(open(f))
  except Exception: pass
BCOR={}
for f in glob.glob(B+'*/corrected.json'):
  sid=f.split('/')[-2]
  try: d=json.load(open(f)); d['_t']=LS.get(sid+'/corrected.json'); BCOR[sid]=d
  except Exception: pass
def l1res(sid,sub='doability/level1/level1_result.json'):
  f=B+sid+'/'+sub
  try: return json.load(open(f))
  except Exception: return None
