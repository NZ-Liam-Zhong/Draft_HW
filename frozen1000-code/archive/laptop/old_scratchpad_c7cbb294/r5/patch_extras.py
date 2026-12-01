p = "isaac_pack_new.py"; s = open(p).read()
a = '''    res["bags"] = bag_items
    if not bag_items:'''
b = '''    # fixer1d: cfg extra_items {bag: [names]} = other contents of the bag (in it at start and in the goal, no check of
    # their own); laid out and held with the task items so targets never land inside them (in-bag layout tweak, recorded)
    for _b, _ex in (cfg.get("extra_items") or {}).items():
        if _b in bag_items:
            bag_items[_b] += [x for x in _ex if x not in bag_items[_b]]
    res["bags"] = bag_items
    if not bag_items:'''
assert s.count(a) == 1; s = s.replace(a, b)
a2 = '''            for k, it in enumerate(order):
                ci, ri = k % cols, k // cols'''
b2 = '''            per, nl = cols * rows, int(grid.get("layers", 1))  # fixer1d: k >= cols*rows goes to the next layer (stacked below)
            if len(order) > per * nl:
                raise RuntimeError(f"{bag}: {len(order)} items do not fit grid {cols}x{rows}x{nl}")
            for k, it in enumerate(order):
                ci, ri = (k % per) % cols, (k % per) // cols'''
assert s.count(a2) == 1; s = s.replace(a2, b2)
open(p, "w").write(s); print("patched")
