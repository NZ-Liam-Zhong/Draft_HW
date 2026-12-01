import sys
p = sys.argv[1]; s = open(p).read()
old = '                    frac = float(inside(pts, ORIGIN_TOL_M).mean())\n                    det["tolerance_m"] = ORIGIN_TOL_M\n'
assert old in s
new = old + '''                    try:
                        _lo, _hi = det.get("box_lo"), det.get("box_hi")
                        _lo = np.asarray(_lo, float); _hi = np.asarray(_hi, float)
                        det["diag_out_low"] = [int((pts[:, i] < _lo[i] - ORIGIN_TOL_M).sum()) for i in range(3)]
                        det["diag_out_high"] = [int((pts[:, i] > _hi[i] + ORIGIN_TOL_M).sum()) for i in range(3)]
                        det["diag_z_pct"] = [round(float(x), 4) for x in np.percentile(pts[:, 2], [1, 5, 25, 50, 75, 95, 99])]
                        det["diag_xyz_min"] = [round(float(x), 4) for x in pts.min(0)]; det["diag_xyz_max"] = [round(float(x), 4) for x in pts.max(0)]
                        import numpy as _np; _np.save("diag_pts_%s.npy" % str(a), pts)
                        try:
                            _pp = self.points("existing_box_stack", full=True); _np.save("diag_pile.npy", _pp)
                        except Exception as _e:
                            det["diag_pile_err"] = str(_e)[:100]
                    except Exception as _e:
                        det["diag_err"] = str(_e)[:200]
'''
open(p, 'w').write(s.replace(old, new))
print('patched')
