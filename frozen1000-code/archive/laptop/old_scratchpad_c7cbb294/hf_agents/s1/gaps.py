import re,numpy as np,sys
s=open(sys.argv[1]).read()
M={}
for m in re.finditer(r'def Mesh "((?:loose_tag|active|white_stack|black_stack|gray_stack)\w*)"',s):
    blk=s[m.start():m.start()+400000]; end=blk.find('\n        }\n'); blk=blk[:end]
    P=np.array([tuple(map(float,t.split(","))) for t in re.findall(r"\(([^()]*)\)",re.search(r"point3f\[\] points = \[([^\]]*)\]",blk).group(1))])
    idx=np.array(list(map(int,re.search(r"int\[\] faceVertexIndices = \[([^\]]*)\]",blk).group(1).split(',')))).reshape(-1,3)
    M[m.group(1)]=(P,idx)
def pt_tri(p,a,b,c):
    # closest point on triangle (Ericson)
    ab=b-a;ac=c-a;ap=p-a;d1=ab@ap;d2=ac@ap
    if d1<=0 and d2<=0: return np.linalg.norm(p-a)
    bp=p-b;d3=ab@bp;d4=ac@bp
    if d3>=0 and d4<=d3: return np.linalg.norm(p-b)
    vc=d1*d4-d3*d2
    if vc<=0 and d1>=0 and d3<=0: v=d1/(d1-d3); return np.linalg.norm(p-(a+v*ab))
    cp=p-c;d5=ab@cp;d6=ac@cp
    if d6>=0 and d5<=d6: return np.linalg.norm(p-c)
    vb=d5*d2-d1*d6
    if vb<=0 and d2>=0 and d6<=0: w=d2/(d2-d6); return np.linalg.norm(p-(a+w*ac))
    va=d3*d6-d5*d4
    if va<=0 and d4-d3>=0 and d5-d6>=0: w=(d4-d3)/((d4-d3)+(d5-d6)); return np.linalg.norm(p-(b+w*(c-b)))
    den=1/(va+vb+vc);v=vb*den;w=vc*den; return np.linalg.norm(p-(a+ab*v+ac*w))
names=list(M); bb={n:(M[n][0].min(0),M[n][0].max(0)) for n in names}
res=[]
for i,a in enumerate(names):
    for b in names[i+1:]:
        (amin,amax),(bmin,bmax)=bb[a],bb[b]
        if (amin>bmax+.003).any() or (bmin>amax+.003).any(): continue
        best=9
        for X,Y in ((a,b),(b,a)):
            P=M[X][0]; Q,F=M[Y]
            T=Q[F]; cen=T.mean(1)
            for p in P:
                d=np.linalg.norm(cen-p,axis=1); near=np.where(d<.02)[0]
                for k in near: best=min(best,pt_tri(p,*T[k]))
        if best<.0012: res.append((best,a,b))
res.sort()
for d,a,b in res[:400]: print('%.2f mm'%(d*1e3),a,b)
print('pairs <1.0mm:',sum(1 for r in res if r[0]<.001),' <0.8mm:',sum(1 for r in res if r[0]<.0008))
