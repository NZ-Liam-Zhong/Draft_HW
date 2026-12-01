#!/bin/bash
# handfix_gates.sh <scene> [twin_subdir]: run the delivery gates (export, roundtrip, Isaac, grain) on a hand-fixed twin
# kept on the NAS (default <scene>/retrofit_failed/twin) through C's exportd, then write the new isaac/ and gate
# results into <scene>/retrofit_failed/result/ so deliver_review.sh can deliver it. 2026-11-06.
s=$1; sub=${2:-retrofit_failed/twin}; NAS=/mnt/nas/Finished_Scenes/rss/$s; W=/autodl-fs/data/rss/hosts/C/handfix/$s
ssh -n -o BatchMode=yes rss-c "rm -rf $W; mkdir -p $W/twin $W/logs; chown -R rss:rss /autodl-fs/data/rss/hosts/C/handfix" >/dev/null 2>&1
rsync -az --exclude run -e "ssh -o BatchMode=yes" $NAS/$sub/ rss-c:$W/twin/ < /dev/null || { echo "push failed"; exit 1; }
ssh -n -o BatchMode=yes rss-c "chown -R rss:rss $W; mkdir -p $W/twin/run; chown rss:rss $W/twin/run; su - rss -c \"python3 -c \\\"import json; open('/autodl-fs/data/rss/hosts/C/exportq/handfix_$s.req.tmp','w').write(json.dumps({'twin':'$W/twin','out':'$W/isaac','logs':'$W/logs'}))\\\" && mv /autodl-fs/data/rss/hosts/C/exportq/handfix_$s.req.tmp /autodl-fs/data/rss/hosts/C/exportq/handfix_$s.req.json\"" 2>&1 | grep -v setlocale
D=/autodl-fs/data/rss/hosts/C/exportq/handfix_$s.done.json
until ssh -n -o BatchMode=yes rss-c "test -f $D" 2>/dev/null; do sleep 20; done
rsync -az -e "ssh -o BatchMode=yes" rss-c:$D $NAS/retrofit_failed/result/handfix_gates.json < /dev/null
rm -rf $NAS/retrofit_failed/result/isaac; rsync -az -e "ssh -o BatchMode=yes" rss-c:$W/isaac/ $NAS/retrofit_failed/result/isaac/ < /dev/null
python3 -I - "$NAS/retrofit_failed/result" <<'PY'
import json, sys
d = sys.argv[1]; g = json.load(open(d + "/handfix_gates.json")); st = json.load(open(d + "/status.json"))
i = st.get("isaac") or {}
for k in ("validation_ok", "roundtrip_ok", "isaac_check_ok", "grain_check_ok"): i[k] = g.get(k)
st["isaac"] = i
try:
    c = json.load(open(d + "/isaac/isaac_check.json"))
    st["verdict"] = {"class": "pass" if c.get("ok") else "local", "tolerance": c.get("tolerance"), "why": "hand fix re-gated on C"}
except Exception:
    st["verdict"] = {"class": "local", "why": "no Isaac report"}
json.dump(st, open(d + "/status.json", "w"), indent=2)
print({k: i.get(k) for k in ("validation_ok", "roundtrip_ok", "isaac_check_ok", "grain_check_ok")}, st["verdict"].get("tolerance"))
PY
ssh -n -o BatchMode=yes rss-c "rm -f $D" >/dev/null 2>&1
