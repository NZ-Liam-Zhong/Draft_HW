p = "/home/rss/hf2/diag_nobag/scene.py"; s = open(p).read()
old = "    scene.add(PEBagSpec(name=pre+'_bag'"
assert s.count(old) == 1
open(p, "w").write(s.replace(old, "    if False: scene.add(PEBagSpec(name=pre+'_bag'"))
