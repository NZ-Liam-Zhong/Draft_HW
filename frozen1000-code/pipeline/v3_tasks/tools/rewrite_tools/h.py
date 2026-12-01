import json
def ck(m,op,v,**a): return {"measure":m,"args":a,"op":op,"value":v,"hold_s":1.0}
def cnt(group,inn,n,**x): return ck("NEEDS_MEASURE:count",">=",n,group=group,inside=inn,**x)
def S(sid,**k): k['sid']='egoinfinity__'+sid; return k
def save(path,L): json.dump(L,open(path,'w'))
