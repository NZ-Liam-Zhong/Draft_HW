cd ~/rss/fixes
OUT=~/rss/fixes/toner_rerun; mkdir -p $OUT
for s in egoinfinity__Video_ed2a305838d7 egoinfinity__Video_a0b9a4aead96 egoinfinity__Video_96e0ff4daf70 egoinfinity__Video_acddec63918a egoinfinity__ae9b57fed79c4c63a6a3f2f330bca223 egoinfinity__9b0e9e45016c4820a312c21cd75c7577; do
  d=$OUT/$s; mkdir -p $d
  base=$s/l1_ref/doability/goal.json
  if [ ! -f $base ]; then gcloud storage cp gs://rss-frozen1000-sync/from_gcp/doability_level1/$s/doability/goal.json $d/base_goal.json >/dev/null 2>&1; base=$d/base_goal.json; fi
  python3 - "$base" "$s/swap_goal.json" "$d/goal.json" <<'PY'
import json,sys,os
b=json.load(open(sys.argv[1])) if os.path.exists(sys.argv[1]) else {"poses":{},"joints":{},"mechanisms":{}}
if os.path.exists(sys.argv[2]):
    s=json.load(open(sys.argv[2]))
    for k in ("poses","joints","mechanisms"): b.setdefault(k,{}).update(s.get(k) or {})
json.dump(b,open(sys.argv[3],"w"),indent=1); print(sys.argv[3], b.get("mechanisms"))
PY
  if [ -d $s/staged/isaac ]; then B=$s/staged; else B=$s/shipped; fi
  OMNI_KIT_ACCEPT_EULA=YES nice -n 5 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $B/isaac --twin $B/twin --goal $d/goal.json --out $d/level1 > $d/l1.log 2>&1
  OMNI_KIT_ACCEPT_EULA=YES nice -n 5 ~/rss/isaac/bin/python ~/rss/isaac_doab/measure_start.py --bundle $B/isaac --twin $B/twin --out $d/start > $d/start.log 2>&1
  python3 - $d $s $B <<'PY'
import json,sys
d,s,B=sys.argv[1:4]
try:
    r=json.load(open(d+"/level1/level1_result.json"))
    fail=[(c["check"]["measure"],c["check"]["args"].get("a"),c["value"],(c.get("detail") or {}).get("history_deferred")) for c in r["checks"] if not c["pass"]]
    l1=f'pass={r.get("pass")} stable={r.get("stable")} {sum(1 for c in r["checks"] if c["pass"])}/{len(r["checks"])} fail={fail} err={r.get("error")}'
except Exception as e: l1=f"L1 ERR {e}"
try:
    m=json.load(open(d+"/start/measure_start.json"))
    dis=[(c["check"]["measure"],c["check"]["args"].get("a")) for c in m["checks"] if c.get("agrees_with_holds_at_start") is False]
    st=f"start_agree={not dis} {dis} stable={m.get('stable')}"
except Exception as e: st=f"START ERR {e}"
print(s,B.split("/")[-1],"|",l1,"|",st)
PY
done >> $OUT/summary.txt 2>&1
echo TONERDONE >> $OUT/summary.txt
