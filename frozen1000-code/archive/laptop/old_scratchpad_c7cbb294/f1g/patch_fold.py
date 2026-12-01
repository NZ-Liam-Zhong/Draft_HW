s=open("fold1i.py").read()
a=s.index("def insert_after(rp):"); b=s.index("rl,rp,cu,cz,lo_c,up_c=best")
new='''def place_insert(L2,ml,mp,rp):
    """smallest slide (along u, toward the tab) so the flipped insert clears the layers and the photo hinge arc"""
    hx,hy,hz=.04125,.05076,.0006; SEP=TH/2+.0004
    for sl in np.arange(0,0.0205,0.0005):
        cu=2*H+math.pi*rp-(iL[0]+sl)
        fp=(np.abs(L2[:,0]-cu)<hx+.002)&(np.abs(L2[:,1]-iL[1])<hy+.002)
        low=L2[(ml|mid)&fp]; up=L2[mp&fp]
        if not len(up): continue
        zlo=(low[:,2].max() if len(low) else 0)+SEP+hz; zhi=up[:,2].min()-SEP-hz
        if zhi<zlo: continue
        cz=(zlo+zhi)/2
        ok=True
        for du in (-hx,hx):
            for dz in (-hz,hz):
                pu=cu+du-H; pz=cz+dz-rp
                if pu>0 and math.hypot(pu,pz)>rp-SEP: ok=False
        if ok: return cu,cz,sl,(cz-hz)-(zlo-SEP-hz),(zhi+SEP+hz)-(cz+hz)
    return None
best=None
for rl in np.arange(0.0010,0.0100,0.0002):
    L1,ml=fold(L0,-H,rl,-1)
    if clear(L1,ml,mid)<GAP: continue
    for rp in np.arange(rl,0.0200,0.0002):
        L2,ml2,mp=build(rl,rp)
        if clear(L2,mp,ml2)<GAP or clear(L2,mp,mid)<GAP: continue
        pi_=place_insert(L2,ml2,mp,rp)
        if pi_ is None: continue
        cu,cz,sl,lo_c,up_c=pi_; IU=iL[0]+sl; best=(rl,rp,cu,cz,lo_c,up_c); break
    if best: break
'''
s=s[:a]+new+s[b:]
s=s.replace('"insert_slide_u_mm":(IU-iL[0])*1000','"insert_slide_u_mm":round((IU-iL[0])*1000,2),"clear_left_mid_mm":clear(L2,ml,mid)*1000,"clear_photo_left_mm":clear(L2,mp,ml)*1000')
open("fold1i.py","w").write(s)
