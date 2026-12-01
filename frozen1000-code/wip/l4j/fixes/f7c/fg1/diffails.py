import ast,re,sys,glob,collections
for f in sorted(glob.glob(sys.argv[1]+'/f7cfc*.md')):
    t=open(f).read().splitlines()
    sid=re.search(r'sid (\S+)',t[1]).group(1) if len(t)>1 else '?'
    arm=None; F={'old':[], 'new':[]}
    for l in t:
        m=re.match(r'(old|new): ',l)
        if m: arm=m.group(1)
        m=re.match(r'\s+(old|new) fails: (.*)',l)
        if m:
            try: F[m.group(1)].append(collections.Counter(ast.literal_eval(m.group(2))))
            except Exception: pass
    def cnt(L):
        c=collections.Counter()
        for x in L: c.update(set(x))
        return c
    co,cn=cnt(F['old']),cnt(F['new'])
    no,nn=len(F['old']),len(F['new'])
    newonly=[f'{k} ({cn[k]}/{nn} vs {co[k]}/{no})' for k in cn if cn[k]/max(nn,1)>co[k]/max(no,1)]
    oldonly=[f'{k} ({co[k]}/{no} vs {cn[k]}/{nn})' for k in co if co[k]/max(no,1)>cn[k]/max(nn,1)]
    print(f'## {f.split("/")[-1][:-3]} {sid}')
    for k in newonly: print('  fails more on NEW:',k[:160])
    for k in oldonly: print('  fails more on OLD:',k[:160])
