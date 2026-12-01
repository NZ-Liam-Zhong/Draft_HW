#!/bin/bash
# fixes_staged_check.sh <staging gs path> [route]
# Read-only pre-flight for a fixes_staged dir: runs the checks the release routes apply and prints OK / MISSING / FAIL / INFO per item.
# Releases nothing, writes nothing. Run it before every REQUEST RELEASE.
# route: auto (default) | goal | twin | pair | kit | eval | l2only
# Needs: gcloud (bucket read), python3. NAS checks run only where /mnt/nas is readable.
# Release agent, 2026-11-16. Approved pipes and pairs are a snapshot of the release agent's lists (see PIPES/PAIRS below);
# a pipe approved later may show FAIL here until this script is refreshed.
set -u
G=${1:?usage: fixes_staged_check.sh gs://rss-frozen1000-sync/fixes_staged/<dir> [route]}; G=${G%/}; ROUTE=${2:-auto}
B=gs://rss-frozen1000-sync
T=$(mktemp -d); trap 'rm -rf "${T:?}"' EXIT
gcloud storage ls -r "$G/" 2>/dev/null | grep -v -E '/$|:$|^$' > "$T/ls.txt"
for f in ACCEPTED VERIFY.json DIFF.patch goal_used.json HOLD; do gcloud storage cat "$G/$f" > "$T/$f" 2>/dev/null || rm -f "$T/$f"; done
NAME=$(basename "$G"); SID=$(echo "$NAME" | sed -E 's/__(tri[0-9]+|fg[0-9]+|f7[a-z]|fixer[0-9a-z]*|moduli|film)$//')
gcloud storage cat "$B/film_reexport/out/$SID/VERIFY.json" > "$T/OUTVERIFY.json" 2>/dev/null || rm -f "$T/OUTVERIFY.json"
for n in $(sed -n "s#^$G/\([^/]*\.npy\)\$#\1#p" "$T/ls.txt"); do printf '%s %s\n' "$n" "$(gcloud storage cat "$G/$n" | md5sum | cut -c1-32)"; done > "$T/npy_md5.txt"
NASD=""; for d in "/mnt/nas/Finished_Scenes/Usable_Scenes_1278/$SID" "/mnt/nas/Finished_Scenes/rss/$SID"; do [ -d "$d" ] && NASD=$d && break; done
python3 - "$T" "$G" "$NAME" "$SID" "$ROUTE" "$NASD" <<'PY'
import json, os, re, sys, hashlib
T, G, NAME, SID, ROUTE, NASD = sys.argv[1:7]
PIPES = set('cf4c0f97 6927dc60 32d233d1 b55b3531 e967b220 c3dacc18 cb476c1d 77febf09 ec82a535 aac3cf2e 629ca18c b91c4766 1b3999cc a49e46a7 e93054d5 75b7c925'.split())
PAIRS = {'1b3999cc': 'a49e46a7', 'e93054d5': '75b7c925'}
res = []
def out(k, ok, msg=''):
    tag = {True: 'OK', False: 'FAIL', None: 'MISSING', 'i': 'INFO'}[ok] if ok in (True, False, None, 'i') else ok
    res.append(tag); print(f'{tag:8s} {k}' + (f': {msg}' if msg else ''))
def rd(n):
    p = os.path.join(T, n); return open(p, 'rb').read() if os.path.exists(p) else None
ls = [l.strip() for l in open(os.path.join(T, 'ls.txt'))]
rel = [l[len(G) + 1:] for l in ls]
npy = dict(l.split() for l in open(os.path.join(T, 'npy_md5.txt')) if l.strip())
md5 = lambda b: hashlib.md5(b).hexdigest()
print(f'== {NAME}  (scene {SID}, route {ROUTE})')
# 1 markers
a = rd('ACCEPTED'); out('ACCEPTED non-empty', None if a is None else (bool(a.strip()) or False), '' if a is None else ('' if a.strip() else 'file is empty'))
out('no HOLD file', rd('HOLD') is None or False, 'HOLD present' if rd('HOLD') is not None else '')
# 2 VERIFY
vb = rd('VERIFY.json'); v = {}
if vb is None: out('VERIFY.json', None)
else:
    try: v = json.loads(vb); out('VERIFY.json parses', True)
    except Exception as e: out('VERIFY.json parses', False, str(e)[:80])
verd = v.get('verdict')
if ROUTE == 'l2only': out('verdict L2-ONLY…', str(verd or '').upper().startswith('L2-ONLY') or (None if verd is None else False), repr(verd))
else: out('verdict == "PASS"', None if verd is None else verd == 'PASS', '' if verd == 'PASS' else f'got {verd!r}')
usda = v.get('scene_usda_md5') or (v.get('level1') or {}).get('bundle_scene_usda_md5')
out('scene_usda_md5 recorded', None if not usda else True, str(usda or '')[:8])
# 3 goal files
gb = rd('goal_used.json'); goal_route = ROUTE in ('auto', 'goal', 'pair', 'kit', 'l2only')
if gb is None:
    out('top-level goal_used.json', None if goal_route else 'i', 'not found at top level' + (' (a goal/ subdir is NOT read)' if any(r.startswith('goal/') for r in rel) else ''))
    need = set()
else:
    out('top-level goal_used.json', True, md5(gb)[:8])
    need = set(re.findall(r'[\w.-]+\.npy', gb.decode('utf-8', 'replace')))
    for n in sorted(need):
        out(f'goal file {n} at top level', True if n in npy else None, npy.get(n, '')[:8])
# 4 level1 block (standing L1-bug rule a-d and the goal routes)
l = v.get('level1') if isinstance(v.get('level1'), dict) else {}
if not l: out('level1 block', None if goal_route else 'i', 'needed for goal / L1-bug-rule releases')
else:
    ru = str(l.get('run_utc') or '')
    out('level1.run_utc >= 2026-11-15T00:58Z', None if not ru else ru[:16] >= '2026-11-15T00:58', ru)
    out('level1.pass true', None if 'pass' not in l else l.get('pass') is True)
    out('level1.stable true', None if 'stable' not in l else l.get('stable') is True)
    gm = l.get('goal_md5') or (v.get('goal_files') or {}).get('goal.json') if isinstance(v.get('goal_files'), dict) else l.get('goal_md5')
    if gb is not None: out('level1.goal_md5 == goal_used.json', None if not gm else gm == md5(gb), f'{str(gm)[:8]} vs {md5(gb)[:8]}')
    rec = dict(l.get('goal_npy_md5') or {}); rec.update(l.get('goal_files_md5') or {})
    if isinstance(v.get('goal_files'), dict): rec.update(v['goal_files'])
    rec = {k.split('/')[-1]: x for k, x in rec.items()}
    for n in sorted(need):
        out(f'npy md5 recorded: {n}', None if n not in rec else (n in npy and rec[n] == npy[n]) or False, f'{str(rec.get(n))[:8]} vs staged {npy.get(n, "-")[:8]}')
if v.get('checks_cover_all_native_predicates') is not True and (ROUTE == 'eval' or (ROUTE == 'auto' and any(r.startswith('staged/') for r in rel))):
    out('checks_cover_all_native_predicates true (eval route)', None if 'checks_cover_all_native_predicates' not in v else False)
# 5 results level1_result.json
lr = [r for r in rel if r.startswith('results/') and r.endswith('level1_result.json')]
out('results/**/level1_result.json', True if lr else (None if goal_route else 'i'), ', '.join(lr[:3]))
# 6 DIFF
db = rd('DIFF.patch'); twin_staged = [r for r in rel if r.startswith(('staged_twin/', 'staged/'))]
if db is None: out('DIFF.patch', None if twin_staged else 'i', 'staged twin/package files exist but no DIFF' if twin_staged else 'no twin change staged')
else:
    t = db.decode('utf-8', 'replace')
    if not t.strip(): out('DIFF.patch', 'i', 'empty (OK only if no staged twin file differs from the NAS)')
    elif re.search(r'(?m)^\d+(,\d+)?[acd]\d+', t) and not re.search(r'(?m)^\+\+\+ ', t): out('DIFF.patch unified format', False, 'ed/normal diff; use diff -u twin/<f> staged_twin/<f>')
    else:
        heads = re.findall(r'(?m)^\+\+\+ (\S+)', t)
        out('DIFF.patch unified format', bool(heads) or False, f'{len(heads)} file(s)')
        for h in heads:
            if h == '/dev/null': out('DIFF entry (deletion)', False, 'a deletion hunk: the route never deletes NAS files; drop it'); continue
            parts = h.split('/'); i = next((k for k, x in enumerate(parts) if x in ('staged_twin', 'staged') or x.startswith('twin')), None)
            if i is None: out(f'DIFF path {h}', False, 'not under staged_twin/ (or twin/, staged/)'); continue
            sub = '/'.join(parts[i + 1:]); cand = [f'staged_twin/{sub}', f'staged/{sub}']
            out(f'DIFF file staged: {sub}', any(c in rel for c in cand) or None)
# 7 kit linkage / film pipe
ob = rd('OUTVERIFY.json')
if ob is not None:
    o = json.loads(ob); st = o.get('base_fixes_staged_dir')
    if st == NAME: out('kit: out/VERIFY base_fixes_staged_dir == this dir', True, st)
    elif ROUTE in ('kit', 'pair'): out('kit: out/VERIFY base_fixes_staged_dir == this dir', False if st else None, f'out/ links {st}')
    else: out('kit: out/VERIFY base_fixes_staged_dir', 'i', f'out/ belongs to {st} (kit route not used; fine for goal/twin releases on the released bundle)')
    bm = o.get('bundle_scene_usda_md5') or o.get('scene_usda_md5')
    if usda and bm: out('kit: bundle md5 == staging scene_usda_md5', bm == usda, f'{bm[:8]} vs {usda[:8]}')
    es = json.dumps(o.get('export_settings') or {}); d = dict(re.findall(r'"(shared_usd_export_md5|patched_usd_export_md5)": "(\w{8})', es))
    sh, pa = d.get('shared_usd_export_md5'), d.get('patched_usd_export_md5')
    out('film pipe approved (snapshot)', any(p in es for p in PIPES) or False, f'shared {sh} patched {pa}')
    if sh in PAIRS: out('film pipe pairing', pa == PAIRS[sh], f'{sh} needs {PAIRS[sh]}, has {pa}')
    out('out/ verdict PASS', o.get('verdict') == 'PASS')
else: out('kit: out/<sid>/VERIFY.json', 'i', 'none (fine for goal/twin-only routes on the released bundle)')
# 8 NAS
if NASD:
    p = os.path.join(NASD, 'isaac', 'scene.usda'); p = p if os.path.exists(p) else os.path.join(NASD, 'scene.usda')
    if os.path.exists(p) and usda:
        nm = md5(open(p, 'rb').read())
        _kitlinked = ob is not None and json.loads(ob).get('base_fixes_staged_dir') == NAME
        if nm == usda: out('NAS scene.usda == VERIFY scene_usda_md5', True, nm[:8])
        elif _kitlinked or ROUTE in ('kit', 'pair'): out('NAS scene.usda', 'i', f'NAS {nm[:8]} != {usda[:8]}: expected, the new bundle ships via the pair route')
        else: out('NAS scene.usda == VERIFY scene_usda_md5', False, f'NAS {nm[:8]}: L1 must run on the NAS bundle for goal/twin-only releases')
    g = os.path.join(NASD, 'level1', 'doability', 'goal.json')
    if gb is not None and os.path.exists(g): out('NAS goal', 'i', 'identical (no-op)' if md5(open(g, 'rb').read()) == md5(gb) else 'DIFFERS: this is a goal replacement and needs a per-scene coordinator OK')
else: out('NAS checks', 'i', 'NAS not readable here (skipped)')
bad = sum(1 for r in res if r in ('FAIL', 'MISSING'))
print(f'== {"READY (no FAIL/MISSING)" if not bad else f"NOT READY: {bad} item(s) FAIL/MISSING"}')
sys.exit(1 if bad else 0)
PY
