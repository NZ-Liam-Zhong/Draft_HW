# fixer1al (coordinator ruling 2026-11-14, option 1): fold option "hinge_in_stack" (default off). The hinge nodes are kept inside the
# z range of the folded stack (A plus the rotated B at each continuation step, +- hinge_margin_m) by L-BFGS-B bounds, so the strap does
# not loop out above / below the stack; its excess length goes along the length axis. Points only; every check unchanged.
import sys
p = sys.argv[1]; s = open(p).read()
def rep(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)
rep("""        _planar = bool(_rs.get("planar", False))
""", """        _planar = bool(_rs.get("planar", False))
        # fixer1al (coordinator ruling 2026-11-14): cfg "hinge_in_stack": true keeps every hinge node inside the z range of the stack
        # (A and the turned B at each step, +- hinge_margin_m) via L-BFGS-B bounds: no strap loop above / below the folded layers.
        _flat = bool(_rs.get("hinge_in_stack", False))
        _hm = float(_rs.get("hinge_margin_m", 0.0))

        def _bk(Xc):
            if not _flat:
                return {}
            _zl = float(Xc[_A | _B, 2].min()) - _hm
            _zh = float(Xc[_A | _B, 2].max()) + _hm
            return {"bounds": [(None, None), (None, None), (_zl, _zh)] * len(_free)}
""")
rep("""            r_ = _min(fg, v0.ravel(), jac=True, method="L-BFGS-B", options=""", """            r_ = _min(fg, v0.ravel(), jac=True, method="L-BFGS-B", **_bk(Xn), options=""")
rep("""        r_ = _min(fg, X[_free].ravel(), jac=True, method="L-BFGS-B", options=""", """        r_ = _min(fg, X[_free].ravel(), jac=True, method="L-BFGS-B", **_bk(X), options=""")
rep("""                "opt_energy": round(float(r_.fun), 4)}
""", """                "opt_energy": round(float(r_.fun), 4)}
        if _flat:
            rep_["hinge_in_stack"] = True
            rep_["hinge_margin_m"] = _hm
""")
open(p, "w").write(s)
print("patched")
