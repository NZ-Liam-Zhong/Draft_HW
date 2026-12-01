import sys,json,math
from pxr import Usd
st=Usd.Stage.Open(sys.argv[1]); p=st.GetPrimAtPath(sys.argv[2])
R=[tuple(v) for v in p.GetAttribute('omniphysics:restShapePoints').Get()]
C=25; Rn=len(R)//C
d=lambda a,b: math.dist(a,b)
row=[sum(d(R[r*C+c],R[r*C+c+1]) for c in range(C-1)) for r in (0,Rn//2,Rn-1)]
col=[sum(d(R[r*C+c],R[(r+1)*C+c]) for r in range(Rn-1)) for c in (0,C//2,C-1)]
print('rows',Rn,'row len',row,'col len',col)
for i in (0,1,2,12,24,25,412,800,824): print(i,[round(x,4) for x in R[i]])
json.dump(R,open(sys.argv[3],'w'))
