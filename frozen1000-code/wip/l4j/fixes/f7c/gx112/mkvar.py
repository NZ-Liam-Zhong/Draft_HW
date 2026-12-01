# mkvar.py SRC_USDA OUT_USDA MODE  (MODE: col | tinf | finf | colx) - edits only the 4 snap joints */*_adhesion_*/snapped_0
import sys, re
src, out, mode = sys.argv[1:4]
L = open(src).read().split('\n'); o = []; inj = False; mech = None
for i, l in enumerate(L):
    m = re.match(r'\s*def Scope "((?:bottom|top)_adhesion_\w+)"', l)
    if m: mech = m.group(1)
    if re.match(r'\s*def PhysicsFixedJoint "snapped_0"', l) and mech: inj = True
    if inj and 'physics:breakTorque' in l and mode in ('tinf',):
        l = re.sub(r'= .*', '= inf', l)
    if inj and 'physics:breakForce' in l and mode in ('finf',):
        l = re.sub(r'= .*', '= inf', l)
    o.append(l)
    if inj and 'physics:jointEnabled' in l:
        if mode in ('col', 'colx'):
            o.append(l[:len(l) - len(l.lstrip())] + 'bool physics:collisionEnabled = 1')
        inj = False; mech = None
open(out, 'w').write('\n'.join(o))
