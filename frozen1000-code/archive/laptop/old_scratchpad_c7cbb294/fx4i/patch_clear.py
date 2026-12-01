p="isaac_pack_4h.py"; s=open(p).read()
old="""        clear = float(cfg.get("clear_m", max(co, ro) + 0.001))
"""
new="""        clear = float(cfg.get("clear_m", max(co, ro) + 0.001))
        if bag in (cfg.get("clear_m_bags") or {}):  # fixer4i: per-bag tent clearance (stacked bags: the tent under the next bag's items)
            clear = float(cfg["clear_m_bags"][bag])
"""
assert s.count(old)==1; s=s.replace(old,new,1); open(p,"w").write(s); print("ok")
