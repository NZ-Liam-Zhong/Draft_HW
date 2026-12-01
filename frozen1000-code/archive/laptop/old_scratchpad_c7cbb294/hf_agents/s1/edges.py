import re,numpy as np,sys
s=open(sys.argv[1]).read(); pat=sys.argv[2]
M={}
for m in re.finditer(r'def Mesh "((?:loose_tag|active)\w*)"',s):
    blk=s[m.start():m.start()+400000]; blk=blk[:blk.find('\n        }\n')]
    P=np.array([tuple(map(float,t.split(","))) for t in re.findall(r"\(([^()]*)\)",re.search(r"point3f\[\] points = \[([^\]]*)\]",blk).group(1))])
    F=np.array(list(map(int,re.search(r"int\[\] faceVertexIndices = \[([^\]]*)\]",blk).group(1).split(',')))).reshape(-1,3)
    E=set()
    for t in F:
        for k in range(3): E.add(tuple(sorted((t[k],t[(k+1)%3]))))
    M[m.group(1)]=(P,np.array(sorted(E)))
def segseg(p1,q1,p2,q2):
    d1=q1-p1;d2=q2-p2;r=p1-p2;a=d1@d1;e=d2@d2;f=d2@r;c=d1@r;b=d1@d2;den=a*e-b*b
    s_=np.clip((b*f-c*e)/den,0,1) if den>1e-14 else 0.0
    t=(b*s_+f)/e
    if t<0: t=0;s_=np.clip(-c/a,0,1)
    elif t>1: t=1;s_=np.clip((b-c)/a,0,1)
    return np.linalg.norm((p1+d1*s_)-(p2+d2*t))
names=[n for n in M if re.match(pat,n)]
others=list(M)
res=[]
for a in names:
    Pa,Ea=M[a]; mid_a=(Pa[Ea[:,0]]+Pa[Ea[:,1]])/2
    for b in others:
        if b==a or (b in names and b<a): continue
        Pb,Eb=M[b]
        if (Pa.min(0)>Pb.max(0)+.003).any() or (Pb.min(0)>Pa.max(0)+.003).any(): continue
        mid_b=(Pb[Eb[:,0]]+Pb[Eb[:,1]])/2; best=9
        for i,(u,v) in enumerate(Ea):
            near=np.where(np.linalg.norm(mid_b-mid_a[i],axis=1)<.02)[0]
            for k in near:
                best=min(best,segseg(Pa[u],Pa[v],Pb[Eb[k,0]],Pb[Eb[k,1]]))
        if best<.0012: res.append((best,a,b))
for d,a,b in sorted(res): print('%.2f mm'%(d*1e3),a,b)
