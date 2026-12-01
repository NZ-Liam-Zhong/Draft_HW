import json, subprocess, sys, collections
B="gs://rss-frozen1000-sync/level2gap"
r=subprocess.run(["nice","-n","15","gcloud","storage","cat",f"{B}/done/*"],capture_output=True,text=True)
ls=subprocess.run(["gcloud","storage","ls",f"{B}/done/"],capture_output=True,text=True).stdout.split()
if r.returncode or r.stderr.strip(): sys.exit("cat failed "+r.stderr[-300:])
dec,i,recs,txt=json.JSONDecoder(),0,[],r.stdout
while True:
    while i<len(txt) and txt[i].isspace(): i+=1
    if i>=len(txt): break
    try: o,i=dec.raw_decode(txt,i); recs.append(o)
    except Exception: n=txt.find("\n{",i); i=len(txt) if n<0 else n+1
if len(recs)<0.98*len(ls): sys.exit(f"short read {len(recs)}/{len(ls)}")
by={}
for j in recs:
    k=(j.get("scene"),str(j.get("group")))
    if k not in by or str(j.get("finished"))>str(by[k].get("finished")): by[k]=j
U=set()
for l in open("/tmp/l2c_queue.tsv"):
    p=l.rstrip("\n").split("\t")
    if len(p)>=2 and p[1].isdigit(): U.add((p[0],p[1]))
scenes=collections.defaultdict(list)
for s,g in U: scenes[s].append(g)
CAT=["strict","relaxed","guard","path","primitive","grasp","physics","budget","start_trivial","start_refused","graph","other"]
def verdict(j):
    if "invariant" in (str(j.get("failure_label") or ""),str(j.get("label") or ""),str(j.get("verdict") or "")): return "invariant"
    if j.get("pass_strict"): return "strict"
    if j.get("pass_relaxed"): return "relaxed"
    l=str(j.get("failure_label") or "")
    return l if l in CAT else "other"
rawother=collections.Counter()
def tally(cut, tag):
    gv=collections.Counter(); sc=collections.Counter(); rows=[]
    for s,gs in sorted(scenes.items()):
        vs=[]
        for g in sorted(gs,key=int):
            j=by.get((s,g))
            if j and (cut is None or str(j.get("finished",""))>=cut):
                v=verdict(j)
                if v=="invariant": gv["invariant_folded"]+=1; continue  # judged inside its operative group (run_gap 9e058c7a)
                vs.append(v); gv[v]+=1
                if v=="other" and tag=="all": rawother[str(j.get("failure_label"))]+=1
                rows.append((s,g,v,j.get("finished",""),j.get("failure_label") or ""))
            else:
                vs.append(None); gv["not_run" if cut is None else "no_result_in_window"]+=1
        if not vs: continue
        run=[v for v in vs if v]
        if not run: sc["not_run"]+=1
        elif all(v=="strict" for v in vs): sc["all_strict"]+=1
        elif all(v in("strict","relaxed") for v in vs): sc["all_strict_or_relaxed(not all strict)"]+=1
        elif any(v in("strict","relaxed") for v in run): sc["some_pass"]+=1
        elif None in vs: sc["none_pass_partly_run"]+=1
        else: sc["none_pass"]+=1
    return gv,sc,rows
out={}
for tag,cut in [("all",None),("since_1927Z_level2_11678400","2026-11-15T19:27"),("since_2125Z_planner_3ee30fe8","2026-11-15T21:25")]:
    gv,sc,rows=tally(cut,tag); out[tag]=(gv,sc)
    if tag=="all": allrows=rows
    print(f"== {tag}: scenes {dict(sc)}"); print("   groups "+", ".join(f"{c} {gv[c]}" for c in CAT+["not_run","no_result_in_window","invariant_folded"] if gv[c]))
print("universe", len(scenes),"scenes",len(U),"groups (queue.tsv); done records",len(recs),"distinct",len(by),"outside universe",len(set(by)-U))
print("other labels", rawother.most_common(12))
with open(sys.argv[1],"w") as f:
    f.write("scene\tgroup\tverdict\tfinished\tfailure_label\n")
    for s,g in sorted(U):
        j=by.get((s,g))
        f.write(f"{s}\t{g}\t{verdict(j) if j else 'not_run'}\t{j.get('finished','') if j else ''}\t{(j or {}).get('failure_label') or ''}\n")
