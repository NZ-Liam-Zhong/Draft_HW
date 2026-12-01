import sys
src=open(sys.argv[1]).read()
def rep(a,b):
    global src
    assert src.count(a)==1, a[:60]; src=src.replace(a,b)
# 1) frame: standing pouch (cfg standing: [bags] or true): normal horizontal, u = in-plane world up (bottom seam -> mouth)
rep("""        e2 = np.cross(n, e1)
        if n[2] < (0.05 if cfg.get("allow_tilt") else 0.5):""",
"""        _st = cfg.get("standing")
        standing = bool(_st is True or (isinstance(_st, list) and bag in _st))
        if standing:
            # fixer1n: standing-pouch drape mode (approved as packer tooling 2026-11-13): the bag normal is horizontal
            # (the goal stands the pouch up); u runs up the pouch (bottom seam -> mouth), the items are held upright
            # (their goal orientation), and gravity runs along the pouch, so the item block sits low, by the bottom seam
            zw = np.array([0.0, 0.0, 1.0])
            e1 = zw - (zw @ n) * n
            if np.linalg.norm(e1) < 0.5:
                raise RuntimeError(f"{bag}: standing mode but the bag normal {np.round(n, 3)} is not horizontal")
            e1 = e1 / np.linalg.norm(e1)
        e2 = np.cross(n, e1)
        if standing:
            res.setdefault("standing", {})[bag] = {"normal": np.round(n, 4).tolist(), "u_up": np.round(e1, 4).tolist()}
        elif n[2] < (0.05 if cfg.get("allow_tilt") else 0.5):""")
# 2) the block low in the pouch: the bottom (u0) wing just long enough for the keep-length tent
rep("""        wings = {"u0": fu0 - ulo, "u1": uhi - fu1, "v0": fv0 - vlo, "v1": vhi - fv1}
        if min(wings.values()) <= hh / 0.97:""",
"""        wings = {"u0": fu0 - ulo, "u1": uhi - fu1, "v0": fv0 - vlo, "v1": vhi - fv1}
        if standing:
            _w0 = hh / 0.97 + float(cfg.get("standing_wing_margin_m", 0.003))
            du_ = (ulo + _w0) - fu0
            if du_ < 0 or wings["u0"] <= hh / 0.97:  # down toward the bottom seam (or up off it), never past the mouth wing
                du_ = min(du_, (uhi - fu1) - _w0) if du_ > 0 else max(du_, -(fu0 - ulo))
                for it in items:
                    move_item(it, du_ * e1)
                fu0, fu1 = fu0 + du_, fu1 + du_
                plateaus = [([fp[0] + du_, fp[1] + du_, fp[2], fp[3]], H) for fp, H in plateaus]
                for it in items:
                    if it in item_shift:
                        item_shift[it]["footprint_uv"][0] = round(item_shift[it]["footprint_uv"][0] + du_, 4)
                        item_shift[it]["footprint_uv"][1] = round(item_shift[it]["footprint_uv"][1] + du_, 4)
                res.setdefault("layout", {}).setdefault(bag, {})["standing_block_shift_up_m"] = round(du_, 4)
            wings = {"u0": fu0 - ulo, "u1": uhi - fu1, "v0": fv0 - vlo, "v1": vhi - fv1}
        if min(wings.values()) <= hh / 0.97:""")
open(sys.argv[2],'w').write(src)
