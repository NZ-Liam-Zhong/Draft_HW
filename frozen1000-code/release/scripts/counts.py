import csv, collections, os
N='/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; S='/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release'
rows=[l.split('\t') for l in open(f'{N}/RELEASE_LOG.tsv').read().splitlines()[1:]]
c=collections.Counter(('ROUND-TRIP (L2-scored)' if 'ROUND-TRIP' in r[2] else r[2]) for r in rows)
grp=collections.Counter()
for k,v in c.items():
    if k.startswith('ROUND-TRIP'): grp[k]+=v; continue
    g='FIX' if k not in ('FILM','FILM (rebase ee429802)','REBUILD','REPOINT','MOVE','NOTE_DROP','SUPERSEDED','SUPERSEDE','ROLLBACK') and not k.startswith('E-RETROFIT') and '+MOVE' not in k else ('FIX+MOVE' if '+MOVE' in k and not k.startswith('E-') else k.split(' ')[0])
    grp[g]+=v
p=list(csv.DictReader(open(f'{N}/FROZEN1000_PATHS.csv')))
out=[x for x in p if not x['path'].startswith(N+'/')]
blk=open(f'{S}/block_prefix.txt').read().split()
print('releases by type:', dict(grp)); print('raw types:', dict(c))
print('FROZEN rows outside Usable:', len(out)); print('blocked ids:', len(blk))
print('MANIFEST rows:', sum(1 for _ in open(f'{N}/MANIFEST.csv'))-1)
