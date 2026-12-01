import sys
src=open(sys.argv[1]).read()
def rep(a,b,cnt=1):
    global src
    assert src.count(a)==cnt, (src.count(a),a[:70]); src=src.replace(a,b)
# carried map
rep("""        plateaus, placed = [], []
        Xs = {it: (item_points(it) - c0) @ Bm for it in items}""",
"""        plateaus, placed = [], []
        Xs = {it: (item_points(it) - c0) @ Bm for it in items}
        # fixer1n: cfg carried {item: carrier}: an item inside another item of this bag (8c34603b's ring in its closed case)
        # moves rigidly with its carrier and is never stacked or laid out on its own (was: stacked on top of the case lid)
        carried = {k: v for k, v in (cfg.get("carried") or {}).items() if k in items and v in items}
        riders = lambda it: [k for k, v in carried.items() if v == it]""")
# grid: skip carried, move riders with carrier
rep("""            order = sorted(items)
            if grid.get("align", True):""","""            order = sorted(i for i in items if i not in carried)
            if grid.get("align", True):""")
rep("""                    move_item(it, np.zeros(3), Rw_, cw0)
                    Xs[it] = ((Xs[it] - Xs[it].mean(0)) @ Rl.T) + Xs[it].mean(0)""",
"""                    move_item(it, np.zeros(3), Rw_, cw0)
                    for rk in riders(it):
                        move_item(rk, np.zeros(3), Rw_, cw0)
                        Xs[rk] = ((Xs[rk] - Xs[it].mean(0)) @ Rl.T) + Xs[it].mean(0)
                    Xs[it] = ((Xs[it] - Xs[it].mean(0)) @ Rl.T) + Xs[it].mean(0)""")
rep("""                move_item(it, dw)
                Xs[it] = Xs[it] + np.array([tu - cu, tv - cv, 0.0])""",
"""                move_item(it, dw)
                Xs[it] = Xs[it] + np.array([tu - cu, tv - cv, 0.0])
                for rk in riders(it):
                    move_item(rk, dw)
                    Xs[rk] = Xs[rk] + np.array([tu - cu, tv - cv, 0.0])""")
# stacking: skip carried, move riders by the same shift
rep("""        for it in sorted(items, key=lambda k: float(Xs[k][:, 2].min())):
            Xl = Xs[it]""","""        for it in sorted((i for i in items if i not in carried), key=lambda k: float(Xs[k][:, 2].min())):
            Xl = Xs[it]""")
rep("""            bodies, frame = item_bodies(it)
            move_item(it, d * n)""","""            bodies, frame = item_bodies(it)
            move_item(it, d * n)
            for rk in riders(it):
                move_item(rk, d * n)
                Xs[rk] = Xs[rk] + np.array([0.0, 0.0, d])
                item_shift[rk] = {"bag": bag, "carried_by": it, "shift_along_normal_m": round(d, 5)}""")
open(sys.argv[2],'w').write(src)
