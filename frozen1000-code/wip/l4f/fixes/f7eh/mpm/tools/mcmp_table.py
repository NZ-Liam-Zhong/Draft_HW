"""fixer 7e: live vs fix table for mcmp/<sid>/{live,fix}.json"""
import json,os,sys
root=sys.argv[1]
for s in sorted(os.listdir(root)):
    p=lambda v:os.path.join(root,s,v+'.json')
    if not (os.path.exists(p('live')) and os.path.exists(p('fix'))):
        print(f"{s[:40]:40s} PENDING"); continue
    L,F=json.load(open(p('live'))),json.load(open(p('fix')))
    for k in L['particles']:
        a,b=L['particles'][k],F['particles'].get(k,{})
        bd=lambda d,x:d['build'][x]*1000
        print(f"{s[:40]:40s} {k[:16]:16s} build mean {bd(a,'mean_z'):8.1f}/{bd(b,'mean_z'):8.1f} p1 {bd(a,'p1'):8.1f}/{bd(b,'p1'):8.1f} | +120 dmean {a['mean_z_change_mm']:7.2f}/{b['mean_z_change_mm']:7.2f} fin {a['end']['finite']}/{b['end']['finite']}")
    def mx(D): 
        fb=D.get('free_bodies',{}); 
        n=[(v['drift_mm'],k) for k,v in fb.items() if 'link' not in k]
        return max(n) if n else (0,'-')
    print(f"{'':40s} max free (non-robot) drift live {mx(L)} fix {mx(F)}  build_s {L['build_s']}/{F['build_s']}")
