import sys; p=sys.argv[1]; t=open(p).read()
def R(a,b):
    global t
    assert t.count(a)==1, a[:60]; t=t.replace(a,b)
R("""        fixed = blk & ~side
        X0 = Xr.copy()
""","""        fixed = blk & ~side
        X0 = Xr.copy()
        # fixer1m: in lifted mode the seams sit right at the items; points that start outside the items' block (seams,
        # corners) stay outside it -- the relax drew GX011138's bag corners in under the items and the edges from them
        # to the plateau cut through the band (start clearance 0.80 mm)
        keep_out = (~blk) if layers_info[bag].get("tent_mode") == "lifted" else np.zeros(len(Xr), bool)
""")
R("""            Xr[fixed] = X0[fixed]
            inb = (Xr[:, 0] > fu0_)""","""            Xr[fixed] = X0[fixed]
            ko = keep_out & (Xr[:, 0] > fu0_) & (Xr[:, 0] < fu1_) & (Xr[:, 1] > fv0_) & (Xr[:, 1] < fv1_)
            if ko.any():
                dd = np.stack([Xr[ko, 0] - fu0_, fu1_ - Xr[ko, 0], Xr[ko, 1] - fv0_, fv1_ - Xr[ko, 1]], 1)
                j_ = dd.argmin(1); ii = np.where(ko)[0]
                Xr[ii[j_ == 0], 0] = fu0_; Xr[ii[j_ == 1], 0] = fu1_; Xr[ii[j_ == 2], 1] = fv0_; Xr[ii[j_ == 3], 1] = fv1_
            inb = (Xr[:, 0] > fu0_)""")
open(p,"w").write(t); print("patched",p)
