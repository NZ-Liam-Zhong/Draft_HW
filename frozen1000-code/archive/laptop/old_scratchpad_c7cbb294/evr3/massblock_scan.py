import glob,os,re,socket,json
H=os.path.expanduser("~/rss")
pat=re.compile(r"^\s*(?:custom\s+)?(?:uniform\s+)?[\w\[\]]+\s+(physics:(?:mass|centerOfMass|diagonalInertia|principalAxes|density))\s*=\s*None\s*$")
files=set(glob.glob(H+"/robosimstudio/examples/live/twins/*__isaac/*.usda"))
for pat_dir in (H+"/fixes*", H+"/l1eval", H+"/film_reexport/out"):
    for root,dirs,fs in os.walk(os.path.expanduser(pat_dir) if "*" not in pat_dir else H):
        pass
for g in ("fixes*/*/*.usda","fixes*/*/*/*.usda","fixes*/*/*/*/*.usda","fixes*/*/*/original/*.usda","fixes*/E_pkgs/*/*.usda","fixes*/E_pkgs/*/original/*.usda",
          "fixes2/E/*/staged/*.usda","fixes2/E/*/staged/original/*.usda","l1eval/*/*/*.usda","l1eval/*/*/original/*.usda"):
    files |= set(glob.glob(H+"/"+g))
seen=set()
for u in sorted(files):
    m=re.search(r"(egoinfinity__[^/]+?|openaoe__[^/]+?|caryx__[^/]+?|holoassist__[^/]+?|reka__[^/]+?|eval_\d+__[^/]+?)(?:__isaac|__level1|__fixed)?(?:/|$)", u)
    sid=m.group(1) if m else u
    try:
        hits=[]; prim=None; ctx=[]
        with open(u, errors="replace") as fh:
            for line in fh:
                mm=re.match(r'^\s*(?:def|over)\s+\w*\s*"([^"]+)"', line)
                if mm: prim=mm.group(1)
                x=pat.match(line)
                if x: hits.append([prim, x.group(1)])
    except Exception: continue
    if hits:
        print(json.dumps({"vm":socket.gethostname(),"sid":sid,"file":u.replace(H,"~/rss"),"n":len(hits),"bodies":sorted({h[0] for h in hits}),"attrs":sorted({h[1] for h in hits})}))
