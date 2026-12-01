import sys; p=sys.argv[1]; t=open(p).read()
def R(a,b):
    global t
    assert t.count(a)==1, a[:60]; t=t.replace(a,b)
R("""                for it in order:
                    X2 = Xs[it][:, :2] - Xs[it][:, :2].mean(0)
                    ww, vv = np.linalg.eigh(X2.T @ X2)
                    ang = -math.atan2(vv[1, 1], vv[0, 1])
""","""                for it in order:
                    X2 = Xs[it][:, :2] - Xs[it][:, :2].mean(0)
                    ww, vv = np.linalg.eigh(X2.T @ X2)
                    ang = -math.atan2(vv[1, 1], vv[0, 1])
                    if grid.get("align") == "obb" and it not in new_points:
                        # fixer1m: turn the item so its largest collider box (the box the start-clearance check uses) runs
                        # along u, not its points' principal axis (GX011138: a 2.4 deg mismatch put a box corner 0.8 mm under the tent)
                        ob = max(pre._collider_obbs(it), key=lambda o: float(np.prod(np.asarray(o[1]) - np.asarray(o[0]))))
                        Q_ = de.qmat(ob[3]); ext_ = np.asarray(ob[1]) - np.asarray(ob[0])
                        ax_ = Bm.T @ Q_[:, int(np.argmax(ext_[:2]))]
                        a_ = math.atan2(ax_[1], ax_[0])
                        a_ = (a_ + math.pi / 2) % math.pi - math.pi / 2
                        ang = -a_
""")
R("""                    Xs[it] = ((Xs[it] - Xs[it].mean(0)) @ Rl.T) + Xs[it].mean(0)
""","""                    Xs[it] = ((Xs[it] - Xs[it].mean(0)) @ Rl.T) + Xs[it].mean(0)
                    if grid.get("align") == "obb" and it not in new_points:
                        # fixer1m: the footprint, plateau and height also cover the collider boxes' corners (what the clearance check reads)
                        cr_ = []
                        for lo_, hi_, p_, q_ in pre._collider_obbs(it):
                            lo_, hi_ = np.asarray(lo_, float), np.asarray(hi_, float)
                            cc_ = np.array([[x, y, z] for x in (lo_[0], hi_[0]) for y in (lo_[1], hi_[1]) for z in (lo_[2], hi_[2])])
                            cr_.append(((cc_ @ de.qmat(q_).T + p_) - c0) @ Bm)
                        Xs[it] = np.concatenate([Xs[it]] + cr_)
                        res.setdefault("obb_align", {})[it] = {"turn_deg": round(math.degrees(ang), 2), "boxes": len(cr_)}
""")
open(p,"w").write(t); print("patched",p)
