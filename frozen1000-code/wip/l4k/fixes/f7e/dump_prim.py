import sys
from pxr import Usd
st = Usd.Stage.Open(sys.argv[1])
for path in sys.argv[2:]:
    p = st.GetPrimAtPath(path)
    print('==', path, p.GetTypeName(), list(p.GetAppliedSchemas()))
    for a in p.GetAttributes():
        v = a.Get()
        s = str(v)
        if len(s) > 120: s = s[:60] + f'... (len {len(v) if hasattr(v,"__len__") else "?"})'
        print('  ', a.GetName(), s)
    for r in p.GetRelationships(): print('  rel', r.GetName(), r.GetTargets())
