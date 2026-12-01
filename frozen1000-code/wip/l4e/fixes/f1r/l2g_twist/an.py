import json,sys
L=[json.loads(l) for l in open(sys.argv[1])]
every=int(sys.argv[2]) if len(sys.argv)>2 else 6
prev={}; acc={}
def unwrap(k,v):
  if k in prev:
    d=v-prev[k]
    while d>180: d-=360
    while d<-180: d+=360
    acc[k]+=d
  else: acc[k]=v
  prev[k]=v; return acc[k]
for r in L:
  if 'ev' in r: print(r); prev.clear(); acc.clear(); continue
  g=unwrap('g',r['grip_deg']); h=unwrap('h',r['head_deg']); p=unwrap('p',r['part_deg'])
  if r['n']%every==0 or r['n']<=4:
    print(f"n{r['n']:3d} t{r['t']:7.2f} cmd{r['cmd_deg']:7.0f} grip{g:7.1f} head{h:7.1f} part{p:6.1f} head-part{h-p:7.1f} {r['state'][:4]} ax{r['axial_mm']:6.3f} F{r['F_press']:5.1f}/{r['F_wait']:5.1f}/{r['F_after_move']:5.1f} dz{1000*(r['tcp_z']-r['head_z']):6.2f} p{r['part_pos']}")
