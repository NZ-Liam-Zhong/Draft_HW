"""l1status_sync.py S [--apply] [--full]: sync Usable/L1_STATUS.csv + L1_NOT_VALID.txt markers from the Level 1 re-score (coordinator 2026-11-17).
Sources: l1rs/outbox.jsonl (latest "result" per sid from the full re-score: l1direct with the released / last-valid goal) and l1rs/flips.tsv.
The 178 bundle-changed scenes (l1rs/lastgoal_map.tsv status found-bundle-changed) keep their release-time status (user decision).
Verdict map: GOAL VALID -> VALID; an L2-only verdict -> L2_ONLY; anything else -> NOT_VALID. Marker present iff verdict != VALID (scene in Usable).
Writes under the release lock (tmp + os.replace); logs counts to HOLD_NOTES. --full: regenerate every non-bundle-changed row from its latest result."""
import csv, datetime, fcntl, io, json, os, sys
S = sys.argv[1]; APPLY = '--apply' in sys.argv; FULL = '--full' in sys.argv
L = '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/l1rs'; U = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'
def vmap(text):
    t = (text or '').upper()
    if t.startswith('GOAL VALID'): return 'VALID'
    if 'L2_ONLY' in t or 'L2-ONLY' in t or 'L2 ONLY' in t: return 'L2_ONLY'
    return 'NOT_VALID'
import re as _re
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
def count_rule(text):  # USER 2026-11-19 SIMPLIFY (orch _hist_ok): only pure episode-count checks fail (->None), stable, 0 breaks, 0 unmeasurable -> L1 OK
    t = str(text or '')
    if not _re.search(r'pass=True stable=True finite=True joint_breaks=0 unmeasurable=0', t): return False
    m = _re.search(r'failing (.*?)(;|$)', t)
    if not m: return False
    items = _re.findall(r'\?\([^)]*\)->[^,;]*', m.group(1))
    return bool(items) and all('count_over_episode)->None' in x for x in items)
bc = set(r['sid'] for r in csv.DictReader(open(f'{L}/lastgoal_map.tsv'), delimiter='\t') if r['status'] == 'found-bundle-changed')
snv = set(r['sid'] for r in csv.DictReader(open(f'{L}/lastgoal_map.tsv'), delimiter='\t') if r['status'] == 'found-source-not-valid')  # coordinator 2026-11-18: only GOAL VALID counts
# last scene-changing release/rollback per sid (UTC): results older than this describe a different bundle -> ignored
lastrel = {}
for _l in open(f'{U}/RELEASE_LOG.tsv').read().splitlines()[1:]:
    _f = _l.split('\t')
    if len(_f) > 2 and _f[2].startswith(('FILM', 'FIX', 'ASSEMBLE', 'REBUILD', 'E-RETROFIT', 'MOVE', 'REPOINT', 'ROLLBACK', 'GOAL', 'TWINFILES', 'E-FILES')):
        try: lastrel[_f[1]] = max(lastrel.get(_f[1], ''), datetime.datetime.fromisoformat(_f[0]).astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
        except Exception: pass
latest = {}  # sid -> (utc, verdict, reason)
allres = {}  # sid -> [(utc, verdict, reason)] for the majority rule (--full)
for l in open(f'{L}/outbox.jsonl', errors='replace'):
    try: o = json.loads(l)
    except Exception: continue
    if o.get('t') != 'result' or not isinstance(o.get('row'), list): continue
    row = o['row']; sid = o.get('sid') or row[0]
    if 'l1direct' not in str(row[1]): continue  # full re-score path only (no agent)
    utc = str(row[7]) if len(row) > 7 else ''
    if str(row[2]).upper().startswith('INFRA') or str(row[5]).upper().startswith('INFRA'): continue  # infra failure is not a verdict
    if utc < lastrel.get(sid, ''): continue  # result predates the current release
    _v = 'VALID' if vmap(row[2]) != 'VALID' and count_rule(row[5]) else vmap(row[2])
    if sid not in latest or utc >= latest[sid][0]: latest[sid] = (utc, _v, str(row[5])[:300])
    allres.setdefault(sid, []).append((utc, _v, str(row[5])[:300]))
flipped = {}  # sid -> utc of a MANUAL flips.tsv row newer than every result (FULL honours it; orch rows don't)
for l in open(f'{L}/flips.tsv'):
    f = l.rstrip('\n').split('\t')
    if len(f) >= 6 and f[5] == 'manual' and f[0] >= lastrel.get(f[1], '') and (f[1] not in latest or f[0] >= latest[f[1]][0]): flipped[f[1]] = f[0]  # col 6 source: manual|orch (missing = orch); only MANUAL flips skip the FULL majority
    if len(f) >= 4 and f[0] >= lastrel.get(f[1], '') and (f[1] not in latest or f[0] >= latest[f[1]][0]): latest[f[1]] = (f[0], vmap('GOAL VALID' if f[3] == 'VALID' else f[3]), f'flip {f[2]} -> {f[3]}')
PENDING = set(a.split('=',1)[1] for a in sys.argv if a.startswith('--pending='))
ORIG = {os.path.basename(x['usable_path'].rstrip('/')): x for x in csv.DictReader(open(f'{S}/batch_l1status/L1_STATUS.csv'))}  # release-time status (coordinator CSV 2026-11-17)
lk = open(f'{S}/.release.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX)
p = f'{U}/L1_STATUS.csv'; rows = list(csv.reader(io.StringIO(open(p, newline='').read()))); c = {k: i for i, k in enumerate(rows[0])}
if 'note' not in c:
    rows[0].append('note'); [r.append('') for r in rows[1:] if r]; c = {k: i for i, k in enumerate(rows[0])}
ch = {'to VALID': 0, 'to NOT_VALID': 0, 'to L2_ONLY': 0, 'unchanged': 0, 'bundle-changed kept': 0, 'no result': 0}; madd = mrem = 0
for r in rows[1:]:
    if not r: continue
    d = r[c['usable_path']].rstrip('/'); sid = os.path.basename(d)
    if sid in bc: ch['bundle-changed kept'] += 1; continue
    if sid in PENDING:
        ch['pending kept'] = ch.get('pending kept', 0) + 1
        if APPLY and FULL: r[c['note']] = 'confirmation run pending'
        continue
    if sid not in latest: ch['no result'] += 1; continue
    if sid in snv and latest[sid][1] != 'VALID' and not any(x[1] == 'VALID' and x[0] >= '2026-11-17T12:00' for x in allres.get(sid, [])):
        ch['source-not-valid kept'] = ch.get('source-not-valid kept', 0) + 1
        if latest[sid][1] != 'VALID' and r[c['l1_verdict']] == 'VALID':  # coordinator 2026-11-20: report, never silently ignore, a failing result on the CURRENT bundle
            _key = f"{sid}\t{latest[sid][0]}"; _seen = f'{S}/snv_reported.txt'
            if _key not in (open(_seen).read().splitlines() if os.path.exists(_seen) else []):
                ch['source-not-valid FAILING (reported)'] = ch.get('source-not-valid FAILING (reported)', 0) + 1
                if APPLY:
                    open(_seen, 'a').write(_key + '\n')
                    open(f'{S}/HOLD_NOTES.txt', 'a').write(f"{datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')} SNV-FAILING {sid}: status VALID (source-not-valid rule keeps it) but re-score {latest[sid][0]} on the current bundle = {latest[sid][1]}: {latest[sid][2][:200]}\n")
                    open(f'{S}/flaky_20261120.tsv', 'a').write('\t'.join([sid, '', '', '', latest[sid][1], 'source-not-valid', 'False', f"{latest[sid][0][:16]} (sync) {latest[sid][2][:300]}"]) + '\n')
        if APPLY and FULL:  # restore the release-time status (original 2026-11-17 L1_STATUS row) + note + matching marker
            o0 = ORIG.get(sid)
            if o0:
                r[c['l1_verdict']] = o0['l1_verdict']; r[c['checked_utc']] = o0['checked_utc']; r[c['reason']] = o0['reason']
                m = f'{d}/L1_NOT_VALID.txt'
                if os.path.isdir(d) and d.startswith(U + '/'):
                    if o0['l1_verdict'] == 'VALID' and os.path.exists(m): os.remove(m); mrem += 1
                    elif o0['l1_verdict'] != 'VALID':
                        open(m + '.tmp_release', 'w').write(f"Level 1 NOT VALID as of {o0['checked_utc']}: {o0['reason']}. Being fixed; this file is removed when the scene passes Level 1. See ../L1_STATUS.csv.\n"); os.replace(m + '.tmp_release', m); madd += 1
            r[c['note']] = 're-score goal never validated'
        continue
    utc, v, why = latest[sid]; note = ''
    if FULL and sid not in flipped:  # coordinator 2026-11-18 (2026-11-20: a newer flips.tsv row wins, as in the hourly path): majority of the re-score runs since 2026-11-17T12:00Z; 2/3 VALID = VALID flagged FLAKY
        sel = sorted(x for x in allres.get(sid, []) if x[0] >= '2026-11-17T12:00')
        if sel:
            nv = sum(1 for x in sel if x[1] == 'VALID'); n = len(sel)
            if nv * 2 > n: v = 'VALID'; note = f'FLAKY {nv}/{n} VALID' if nv < n else ''
            else:
                bad = [x for x in sel if x[1] != 'VALID']; v = bad[-1][1]; why = bad[-1][2]
                if nv * 2 == n: note = f'TIE {nv}/{n} VALID (counted NOT_VALID)'
                elif nv: note = f'{nv}/{n} VALID'
            utc = sel[-1][0]
    if not FULL and utc <= r[c['checked_utc']] and v == r[c['l1_verdict']]: ch['unchanged'] += 1; continue
    if v == r[c['l1_verdict']] and not FULL: ch['unchanged'] += 1; continue
    if v != r[c['l1_verdict']]: ch['to ' + v] += 1
    else: ch['unchanged'] += 1
    if APPLY:
        r[c['l1_verdict']] = v; r[c['checked_utc']] = utc; r[c['reason']] = '' if v == 'VALID' else why
        if FULL: r[c['note']] = note
        m = f'{d}/L1_NOT_VALID.txt'
        if os.path.isdir(d) and d.startswith(U + '/'):
            if v == 'VALID' and os.path.exists(m): os.remove(m); mrem += 1
            elif v != 'VALID':
                open(m + '.tmp_release', 'w').write(f'Level 1 {v.replace("_", " ")} as of {utc}: {why}. Being fixed; this file is removed when the scene passes Level 1. See ../L1_STATUS.csv.\n'); os.replace(m + '.tmp_release', m)
                madd += 1
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import provisional as _pv; _pv.enforce(rows, c)  # USER 2026-11-20: PROVISIONAL notes are never overwritten
if APPLY:
    o = io.StringIO(); csv.writer(o, lineterminator='\n').writerows(rows); open(p + '.tmp_release', 'w', newline='').write(o.getvalue()); os.replace(p + '.tmp_release', p)
tot = {}
for r in rows[1:]:
    if r: tot[r[c['l1_verdict']]] = tot.get(r[c['l1_verdict']], 0) + 1
msg = f"{datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')} L1_STATUS sync{' FULL' if FULL else ''}{'' if APPLY else ' (dry-run)'}: {ch}; markers written {madd}, removed {mrem}; totals {tot}"
if APPLY: open(f'{S}/HOLD_NOTES.txt', 'a').write(msg + '\n')
print(msg)
