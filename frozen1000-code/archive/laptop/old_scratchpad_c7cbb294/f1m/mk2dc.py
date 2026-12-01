import json,shutil,os
D=os.path.expanduser("~/rss/fixes1c/egoinfinity__2dc16d710a1942b8bec0a8cfe82b0f5f")
src,dst=D+"/twin",D+"/twin_d95"
assert not os.path.exists(dst)
shutil.copytree(src,dst,ignore=shutil.ignore_patterns("__pycache__"))
p=dst+"/scene.py"; t=open(p).read()
a="scene.add(rss.bag(name=n,size=(.10,.075),cells=(12,9),"; assert t.count(a)==1
t=t.replace(a,"scene.add(rss.bag(name=n,size=(.10,.095),cells=(12,9),")
t=t.replace("# Small zip bags use the shipped two-layer bag shell, with polymer film parameters.",
 "# Small zip bags use the shipped two-layer bag shell, with polymer film parameters.\n# fixer1m 2026-11-13 (capacity precedent): bag depth 75 -> 95 mm, measured from the source (t=20.5 s: the bag hangs ~2 case sizes deep with a case inside).",1)
open(p,"w").write(t)
q=dst+"/task.json"; j=json.load(open(q))
j["notes"]+= " Small zip bags are 100 x 95 mm (depth widened from 75 mm per the source: at t=19.5-21 s a closed 52 x 48 mm case hangs inside a bag about two case sizes deep and wide; capacity precedent, fixer1m 2026-11-13)."
json.dump(j,open(q,"w"),indent=2)
print("ok")
