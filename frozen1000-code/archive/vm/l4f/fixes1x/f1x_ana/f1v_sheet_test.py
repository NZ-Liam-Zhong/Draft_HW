import sys,json,numpy as np
from pxr import Usd,UsdGeom
sd=sys.argv[1]; dd=sys.argv[2]
st=Usd.Stage.Open(sd+"/acc_bundle/isaac/scene.usda")
pr=json.load(open(sd+"/v1d/pack_result.json")); print("gate pen", pr["gate"]["film_points_inside_items"])
film=np.load(dd+"/bag_holographic_bag.npy")
def ptri(p,a,b,c):
    # closest point on triangle (Ericson)
    ab,ac,ap=b-a,c-a,p-a; d1,d2=ab@ap,ac@ap
    if d1<=0 and d2<=0: return a
    bp=p-b; d3,d4=ab@bp,ac@bp
    if d3>=0 and d4<=d3: return b
    vc=d1*d4-d3*d2
    if vc<=0 and d1>=0 and d3<=0: return a+ab*(d1/(d1-d3))
    cp=p-c; d5,d6=ab@cp,ac@cp
    if d6>=0 and d5<=d6: return c
    vb=d5*d2-d1*d6
    if vb<=0 and d2>=0 and d6<=0: return a+ac*(d2/(d2-d6))
    va=d3*d6-d5*d4
    if va<=0 and (d4-d3)>=0 and (d5-d6)>=0: return b+(c-b)*((d4-d3)/((d4-d3)+(d5-d6)))
    den=1/(va+vb+vc); return a+ab*vb*den+ac*vc*den
for k in ("01","02","03"):
    P=np.load(dd+"/item_packet_%s.npy"%k)
    prim=st.GetPrimAtPath("/root/Deformables/packet_"+k)
    tri=np.array(prim.GetAttribute("omniphysics:restTriVtxIndices").Get()).reshape(-1,3)
    assert tri.max()<len(P),(tri.max(),len(P))
    # authored-mesh box test like the evaluator (packet frame = prim xform, rest/authored points)
    lo,hi=P.min(0),P.max(0)
    near=np.where(np.all((film>lo-0.003)&(film<hi+0.003),1))[0]
    res=[]
    for i in near:
        x=film[i]; best=(9,None)
        for t in tri:
            q=ptri(x,*P[t]); d=np.linalg.norm(x-q)
            if d<best[0]:
                n=np.cross(P[t[1]]-P[t[0]],P[t[2]]-P[t[0]]); n/=np.linalg.norm(n); best=(d,float((x-q)@n))
        res.append((i,best[0],best[1],x[2]-P[:,2].mean()))
    res=np.array(res) if res else np.zeros((0,4))
    above=res[:,3]>0
    print("packet_%s n_sheet %d thick_extent_mm %.2f near_film %d min_dist_mm %.2f  n<0.5mm %d n<1mm %d | film above sheet %d below %d"%(
        k,len(P),(P[:,2].max()-P[:,2].min())*1e3,len(res),res[:,1].min()*1e3 if len(res) else -1,(res[:,1]<5e-4).sum(),(res[:,1]<1e-3).sum(),above.sum(),(~above).sum()))
    # crossing: film points within sheet xy footprint whose side flips vs their film layer
    for r in sorted(res.tolist(),key=lambda r:r[1])[:4]: print("   film %d dist %.2f mm signed %.2f mm dz_vs_sheet %.2f mm"%(r[0],r[1]*1e3,r[2]*1e3,r[3]*1e3))
