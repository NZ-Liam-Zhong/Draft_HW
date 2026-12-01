import json,sys
sys.path.insert(0,'../tools')
from h import ck,cnt
def S(sid,**k): k['sid']=sid; return k
def save(path,L): json.dump(L,open(path,'w'))
