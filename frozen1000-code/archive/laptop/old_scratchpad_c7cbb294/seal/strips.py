import re,sys,math
f=sys.argv[1]
txt=open(f).read()
# iterate over strip Xforms under /root/Mechanisms: need seal name context
cur=None; out=[]
lines=txt.split('\n')
i=0; seal=None
for i,l in enumerate(lines):
    m=re.match(r"\s*def Scope \"([^\"]+)\"",l)
    m2=re.match(r'\s*def Xform "((?:top|bottom)_\d+)"',l)
    if m2 and seal:
        blk='\n'.join(lines[i:i+25])
        t=re.search(r'xformOp:translate = \(([^)]*)\)',blk); s=re.search(r'xformOp:scale = \(([^)]*)\)',blk)
        o=re.search(r'xformOp:orient = \(([^)]*)\)',blk)
        out.append([seal,m2.group(1),[float(x) for x in t.group(1).split(',')],[float(x) for x in s.group(1).split(',')],[float(x) for x in o.group(1).split(',')]])
        continue
    if m and not m2: seal=m.group(1)
    a=re.match(r'\s*def OmniPhysicsVtxXformAttachment "((?:top|bottom)_\d+)_attachment"',l)
    if a and seal:
        blk='\n'.join(lines[i:i+8]); p=re.search(r'localPositionsSrc1 = \[(.*?)\]',blk)
        pts=[[float(y) for y in x.split(',')] for x in re.findall(r'\(([^)]*)\)',p.group(1))]
        for r in out:
            if r[0]==seal and r[1]==a.group(1): r.append(pts)
for r in out:
    pass
    pts=r[5] if len(r)>5 else []
    zs=[p[2] for p in pts]
    print('%-14s %-9s z=%.1f half=%s maxlocz=%.1f tilt=%.2f'%(r[0],r[1],r[2][2]*1000,[round(x*1000,1) for x in r[3]],max(abs(z) for z in zs)*1000 if zs else -1, 2*math.acos(min(1,abs(r[4][0])))))
