import re,json
from lib5 import *
rows=[]
def S(o,m,a='',b='',op=None,h0=False):
    r=[]
    for c in o:
        if c.get('measure')!=m: continue
        ar=c.get('args',{})
        if not re.search(a,str(ar.get('a',''))): continue
        if not re.search(b,str(ar.get('b',''))): continue
        if op and c.get('op')!=op: continue
        if bool(c.get('holds_at_start'))!=h0: continue
        r.append(c)
    return r
def A(c): return [x['args']['a'] for x in c]
def NM(m,args,op,val,interim=None,note=None):
    c={'measure':nm_(m),'args':args,'op':op,'value':val}
    if interim: c['interim_permutation_tolerant']=interim
    if note: c['note']=note
    return c
def RX(cs,v): return [setv(c,value=v) for c in cs]
def sc(sid,fn):
    k,d=load(sid); o=d.get('success',{}).get('checks',[])
    r=fn(o,d)
    core=r['core']; proc=r.get('proc',[]); nmc=r.get('nmc',[])
    # tri6 promotion handled by caller via extra
    rows.append(emit(sid,k,d,o,core,proc,nmc,r.get('nm',[]),r.get('extra',[]),r.get('missing',''),r.get('notes',''),attn=r.get('attn','')))
def PAIR(sid,note,state=None,extra=(),nmx=(),proc=(),**kw):
    pass
