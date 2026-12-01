import json,datetime as dt,re
J=json.load(open('joined.json'))
N=dt.datetime(2026,11,14,3,10,tzinfo=dt.timezone.utc)
def P(s):
    s=s.replace('Z','+00:00').replace(' ','T')
    if re.search(r'[+-]\d{4}$',s): s=s[:-2]+':'+s[-2:]
    t=dt.datetime.fromisoformat(s)
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
orchpass=set(l.split()[2] for l in open('orch_pass.txt'))
NORERUN=('SUPERSEDE','NOTE_DROP','RULE_NOTE','VERIFIED_NOOP')
res={}
for r in J:
    run=P(r['run'])
    rels=[(P(t),ft) for t,ft,_ in r['rl'] if t!='None' and not ft.startswith(NORERUN)]
    lastrel=max([t for t,_ in rels],default=None)
    relafter=[(t,ft) for t,ft in rels if t>run]
    rrs=[P(x[0]) for x in r['rr']]
    lastrr=max(rrs,default=None)
    acc=[(P(v['ACCEPTED']),d) for d,v in r['staged'].items() if 'ACCEPTED' in v]
    lastacc=max(acc,default=None)
    inq=bool(r['want'] or r['runq'] or any(n in orchpass for n in r['names']+[r['sid']]) or any(i>66 for i,_,_ in r['inj']))
    ts=any(x[2]=='1' for x in r['rr'])
    hr_open=[h for h in r['hr'] if h[2].strip().lower() in ('open',) or h[2].lower().startswith('routed')]
    a = lastacc and (lastrel is None or lastacc[0]>lastrel)
    b = bool(relafter) and (lastrr is None or lastrr< max(t for t,_ in relafter))
    c = (r['fc']=='check_defect' or ts or 'toolkit_suspect' in r['na']) and run<N
    res[r['id']]=dict(sid=r['sid'],fc=r['fc'],run=r['run'],inq=inq,A=bool(a),acc=str(lastacc[0])[:16] if lastacc else '',lastrel=str(lastrel)[:16] if lastrel else '',B=b,relafter=[(str(t)[:16],ft[:20]) for t,ft in relafter],C=c,ts=ts,hr=[h[2][:30] for h in hr_open],owner=r['owner'],na=r['na'][:70],fq=(r['fq'][-1][1]+' | '+r['fq'][-1][4][:70]) if r['fq'] else '')
json.dump(res,open('auto.json','w'),indent=1)
for k,v in res.items():
    flags=''.join(f for f in 'ABC' if v[f])+('D' if v['inq'] else '')+('G' if v['hr'] else '')
    print(f"{k[:14]:14} {v['fc'][:6]:6} {v['run'][5:16]} {flags:5} acc={v['acc'][5:]} rel={v['lastrel'][5:]} ra={v['relafter'][-1:]} | {v['fq'][:80]} | {v['na'][:50]}")
