p="isaac_pack_4h.py"; s=open(p).read()
old="""        _topo = bag in (cfg.get("topology_layers") or {})
"""
new="""        _topo = bool(((cfg.get("topology_layers") or {}).get(bag) or {}).get("pack", True)) if bag in (cfg.get("topology_layers") or {}) else False
"""
assert s.count(old)==1; s=s.replace(old,new,1); open(p,"w").write(s); print("ok")
