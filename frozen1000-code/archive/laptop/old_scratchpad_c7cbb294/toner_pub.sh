cd ~/rss/fixes
for s in egoinfinity__Video_ed2a305838d7 egoinfinity__Video_a0b9a4aead96 egoinfinity__Video_96e0ff4daf70 egoinfinity__Video_acddec63918a egoinfinity__ae9b57fed79c4c63a6a3f2f330bca223; do
 d=toner_rerun/$s; L=$d/level1/level1_result.json; G=$d/goal.json
 [ $s = egoinfinity__Video_ed2a305838d7 ] && L=$d/level1_path/level1_result.json && G=$d/goal_path.json
 python3 - $s $L $G $d <<'PY'
import json,sys,shutil
s,L,G,d=sys.argv[1:5]
r=json.load(open(L)); m=json.load(open(d+"/start/measure_start.json"))
dis=[c["check"] for c in m["checks"] if c.get("agrees_with_holds_at_start") is False]
ok=r["pass"] and not dis
v=json.load(open(f"{s}/VERIFY.json"))
v.setdefault("history",[]).append({"superseded_verdict":v.get("verdict"),"after_level1":v.get("after",{}).get("level1")})
v["recheck_2026_11_12"]={"evaluator":"isaac_doab doab_eval 2b780852 (sequence/min_presses deferred to L2 as history)","goal":"saved L1 goal + swap goal" + (" (old toner by prim path: 'cartridge' resolves to cartridge_2 in 2b780852)" if "ed2a" in s else ""),
 "level1":{"pass":r["pass"],"stable":r["stable"],"checks":f'{sum(1 for c in r["checks"] if c["pass"])}/{len(r["checks"])}'},"start_agreement":not dis}
v["verdict"]="PASS" if ok else "FAIL"; v["goal_valid_after"]=bool(r["pass"]); v["start_agreement_after"]=not dis
json.dump(v,open(f"{s}/VERIFY.json","w"),indent=1); shutil.copy(G,f"{s}/goal_used_recheck.json"); print(s,v["verdict"])
PY
 if grep -q '"verdict": "PASS"' $s/VERIFY.json; then touch $s/ACCEPTED; gsutil -q cp $s/VERIFY.json $s/goal_used_recheck.json $s/ACCEPTED gs://rss-frozen1000-sync/fixes_staged/$s/; fi
done
