#!/bin/bash
# diag_scene.sh <scene> [twin_subdir]: export a NAS twin with today's exporter on C (exportd) and print what fails in
# Isaac (rigid rest drift, soft pieces, mechanisms). Read-only on the NAS. 2026-11-06.
s=$1; sub=${2:-twin}; NAS=/mnt/nas/Finished_Scenes/rss/$s; W=/autodl-fs/data/rss/hosts/C/diag/$s; Q=/autodl-fs/data/rss/hosts/C/exportq
ssh -n -o BatchMode=yes rss-c "rm -rf $W; mkdir -p $W/twin $W/logs" >/dev/null 2>&1
rsync -az --exclude run -e "ssh -o BatchMode=yes" $NAS/$sub/ rss-c:$W/twin/ < /dev/null || exit 1
ssh -n -o BatchMode=yes rss-c "mkdir -p $W/twin/run; chown -R rss:rss /autodl-fs/data/rss/hosts/C/diag; su - rss -c \"python3 -c \\\"import json; open('$Q/diag_$s.req.tmp','w').write(json.dumps({'twin':'$W/twin','out':'$W/isaac','logs':'$W/logs'}))\\\" && mv $Q/diag_$s.req.tmp $Q/diag_$s.req.json\"" 2>&1 | grep -v setlocale
until ssh -n -o BatchMode=yes rss-c "test -f $Q/diag_$s.done.json" 2>/dev/null; do sleep 15; done
ssh -n -o BatchMode=yes rss-c "rm -f $Q/diag_$s.done.json; python3 - $W/isaac <<'PY'
import json, sys
d = sys.argv[1]
try: c = json.load(open(d + '/isaac_check.json'))
except Exception as e: print('NO ISAAC REPORT', e); sys.exit()
print('ISAAC', 'PASS' if c.get('ok') else 'FAIL', c.get('tolerance'), 'finite', c.get('finite'))
for r in (c.get('rest_failures') or [])[:8]: print('  rigid', r['body'].split('/')[-1], round(r['drift_m']*1000,1), 'mm')
for x in sorted(c.get('deformables') or [], key=lambda x: -(x.get('max_point_motion_m') or 0))[:8]:
    if (x.get('max_point_motion_m') or 0) > 0.05 or (x.get('lowest_point_drop_m') or 0) > 0.02 or not x.get('finite'):
        print('  soft', x['prim'].split('/')[-1], 'motion', round(1000*(x.get('max_point_motion_m') or 0)), 'mm drop', round(1000*(x.get('lowest_point_drop_m') or 0)), 'finite', x.get('finite'))
for m in c.get('mechanisms') or []:
    if m.get('ok') is False: print('  mech', m.get('name'), (m.get('errors') or [''])[0][:120])
PY" 2>&1 | grep -v setlocale
