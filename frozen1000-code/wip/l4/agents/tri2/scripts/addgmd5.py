"""addgmd5.py <sid> <run> <goal file in run source> [npy...] [--job J]: add level1.goal_md5 / goal_npy_md5 to work/stage/<sid>__tri2/VERIFY.json
from the files the run loaded (local: runs/<sid>/<goal>; pool: the job's input tarball), check == staged copies, re-upload VERIFY."""
import sys,json,hashlib,os,subprocess,tarfile,tempfile
a=sys.argv[1:]; job=None
if '--job' in a: i=a.index('--job'); job=a[i+1]; a=a[:i]+a[i+2:]
sid,run,goal,npys=a[0],a[1],a[2],a[3:]
T=os.path.expanduser('~/rss/agents/tri2'); R=f'{T}/runs/{sid}'; O=f'{T}/work/stage/{sid}__tri2'
md5=lambda p: hashlib.md5(open(p,'rb').read()).hexdigest()
if job:
    d=tempfile.mkdtemp(); subprocess.check_call(['gsutil','-q','cp',f'gs://rss-frozen1000-sync/jobpool/inputs/tri2/{job}/{job}.tgz',d])
    tf=tarfile.open(f'{d}/{job}.tgz'); tf.extractall(d, members=[m for m in tf.getmembers() if m.name.endswith(('goal.json','.npy'))])
    src_goal=f'{d}/{job}/goal.json'; src=lambda n: f'{d}/{job}/{n}'; where=f'pool job {job} input (goal.json the runner loaded)'
else:
    src_goal=f'{R}/{goal}'; src=lambda n: f'{R}/{n}'; where=f'runs/{sid}/{goal} (the file passed to level1.py --goal in run {run})'
g=md5(src_goal); n={x:md5(src(x)) for x in npys}
assert g==md5(f'{O}/goal_used.json'), 'goal mismatch'
for x in npys: assert n[x]==md5(f'{O}/{x}'), x
V=json.load(open(f'{O}/VERIFY.json'))
for k in ('level1','L1_after'):
    V[k]['goal_md5']=g; V[k]['goal_npy_md5']=n; V[k]['goal_source']=where
V['goal_md5']=g; V['goal_npy_md5']=n
json.dump(V,open(f'{O}/VERIFY.json','w'),indent=1)
subprocess.check_call(['gsutil','-q','cp',f'{O}/VERIFY.json',f'gs://rss-frozen1000-sync/fixes_staged/{sid}__tri2/VERIFY.json'])
print(sid,g[:8],{k:v[:8] for k,v in n.items()})
