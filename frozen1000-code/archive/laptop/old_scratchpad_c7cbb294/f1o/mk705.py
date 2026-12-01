import json,shutil,os
D=os.path.expanduser("~/rss/fixes1c/egoinfinity__705bcec19338431896d11305420affa1")
src,dst=D+"/twin",D+"/twin_w112"
assert not os.path.exists(dst)
shutil.copytree(src,dst,ignore=shutil.ignore_patterns("__pycache__"))
p=dst+"/scene.py"; t=open(p).read()
a="scene.add(rss.bag(name=name,size=(.14,.102),cells=(20,14),at=at,"; assert t.count(a)==1
t=t.replace(a,"scene.add(rss.bag(name=name,size=(.14,.112),cells=(20,16),at=at,")
b="# Unsealed polyethylene pockets. Clear polymer, two sewn layers, no welded rigid proxy."; assert t.count(b)==1
t=t.replace(b,b+"\n# fixer1o 2026-11-13 (capacity precedent): sleeve width 102 -> 112 mm, measured from the source (t=1 s and t=7.5 s: sleeve about 1.4-1.5 card widths; card 80 mm).",1)
open(p,"w").write(t)
q=dst+"/task.json"; j=json.load(open(q))
j["notes"]+= " Clear sleeves are 140 x 112 mm (width widened from 102 mm per the source: at t=1 s and t=7.5 s a sleeve is about 1.4-1.5 widths of the 80 mm card; capacity precedent, fixer1o 2026-11-13)."
json.dump(j,open(q,"w"),indent=2)
print("ok")
