s=open("fold1i.py").read()
s=s.replace('''def build(rl,rp):
    L1,ml=fold(L0,-H,rl,-1); L2,mp=fold(L1,H,rp,+1); return L2,ml,mp''','''ORDER=os.environ.get("ORDER","lf")  # lf: left folds first (photo on top); pf: photo first (left on top)
def build(rl,rp):
    if ORDER=="pf":
        L1,mp=fold(L0,H,rp,+1); L2,ml=fold(L1,-H,rl,-1); return L2,ml,mp
    L1,ml=fold(L0,-H,rl,-1); L2,mp=fold(L1,H,rp,+1); return L2,ml,mp''')
s=s.replace("low=L2[(ml|mid)&fp]","low=L2[((ml|mid) if ORDER=='lf' else mid)&fp]")
a=s.index("best=None\nfor rl"); b=s.index("rl,rp,cu,cz,lo_c,up_c=best")
s=s[:a]+'''best=None; cands=[]
for rl in np.arange(0.0010,0.0100,0.0002):
    for rp in np.arange(0.0010,0.0120,0.0002):
        if ORDER=="lf":
            if cands and rl+rp>=min(c[0]+c[1] for c in cands): continue
        elif cands and rl+rp>=min(c[0]+c[1] for c in cands): continue
        L2,ml2,mp=build(rl,rp)
        top,bot=(mp,ml2) if ORDER=="lf" else (ml2,mp)
        if clear(L2,bot,mid)<GAP or clear(L2,top,bot)<GAP or clear(L2,top,mid)<GAP: continue
        pi_=place_insert(L2,ml2,mp,rp)
        if pi_ is None: continue
        cu,cz,sl,lo_c,up_c=pi_; cands.append((rl,rp,cu,cz,lo_c,up_c,iL[0]+sl)); break
best=min(cands,key=lambda c:c[0]+c[1]); IU=best[6]; best=best[:6]
'''+s[b:]
s=s.replace('"r_left_mm":rl*1000','"order":ORDER,"r_left_mm":rl*1000')
s=s.replace("(left panel r={rl*1000:.1f} mm, then photo panel+tab r={rp*1000:.1f} mm on top)","(order {ORDER}: left r={rl*1000:.1f} mm, photo+tab r={rp*1000:.1f} mm)")
open("fold1i.py","w").write(s)
