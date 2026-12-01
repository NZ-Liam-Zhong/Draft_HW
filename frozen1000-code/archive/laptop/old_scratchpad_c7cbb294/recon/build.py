import sys, os, glob, json, csv, re, collections, hashlib, fcntl, tempfile
from datetime import datetime, timezone
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'load.py')).read())
_L1X2 = S + 'l1x/l1x2_list.tsv'
L1X2 = {l.split('\t')[1] for l in open(_L1X2) if l.strip()} if os.path.exists(_L1X2) else set()
# 2026-11-13 L1 re-run (feeder3, l1x): rows for the current released scene versions; infra failures carry no verdict
_RERUN = os.path.expanduser('~/Desktop/doability_l1_rerun_20261113_results.csv')
_SUS = S + 'l1x/suspect_rows.tsv'  # eval re-runs scored on a reconverted task (not the package's own): no evidence until re-run
_suspect = {(r['scene'], r['launched_utc']) for r in csv.DictReader(open(_SUS), delimiter='\t')} if os.path.exists(_SUS) else set()
if os.path.exists(_RERUN):
    for r in csv.DictReader(open(_RERUN)):
        if (r.get('scene'), r.get('launched_utc')) in _suspect: continue
        if r.get('verdict') and r['verdict'] != 'INFRA FAIL':
            r['_f'] = os.path.basename(_RERUN); DESK.append(r)
EV = S + 'evr3/'

def T(s):
    if not s: return None
    s = s.strip()
    for f in ('%Y-%m-%dT%H:%M:%S%z', '%Y-%m-%dT%H:%M:%SZ', '%Y-%m-%dT%H:%MZ'):
        try:
            d = datetime.strptime(s, f)
            return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    try:
        d = datetime.fromisoformat(s.replace('Z', '+00:00'))
        return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
    except Exception:
        return None
SENT = T('2026-11-12T00:00:00Z')
def U(d):
    if d == SENT: return 'unknown(earlier fix run)'
    return d.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') if d else ''

# evaluator release timeline (from evaluator agent, deploy ledger)
REL_HOTFIX = T('2026-11-13T02:46:39Z')   # named regions
REL_A = T('2026-11-13T04:45:14Z')        # upright axis honoured with b
REL_C = T('2026-11-13T06:28:54Z')        # B/C deformable containment (film/pocket)
REL_D = T('2026-11-13T06:53:48Z')        # latch/seal joint breaks (D)
REL_G = T('2026-11-13T10:50:07Z')
REL_H = T('2026-11-13T15:32:03Z')        # name map (current)
T_UPD = T('2026-11-13T16:47:00Z')        # upd_final / desktop corrected_verdict merge
T_PM = T('2026-11-13T16:45:00Z')         # pmres re-score (toolkit H)
TOOLKIT_T = {'53025162': T('2026-11-12T23:54:00Z'), 'ebf6a22c': REL_HOTFIX, 'acf5b8cc': REL_A, '7640d816': T('2026-11-13T05:16:15Z'),
             'a915a353': T('2026-11-13T06:26:15Z'), '9831a772': REL_D, 'c150ef9b': T('2026-11-13T07:17:05Z'), 'e1282e76': REL_G, '7b210fe6': REL_H}

VMAP = {'GOAL VALID': 'VALID', 'CHECK DEFECT': 'check_defect', 'SCENE DEFECT': 'scene_defect', 'NOT SHOWN': 'not_shown',
        'GOAL INVALID': 'goal_invalid', 'NOT APPLICABLE': 'not_applicable', 'GOAL NOT MEASURED': 'other'}
def vclass(line):
    line = (line or '').strip()
    for k in sorted(VMAP, key=len, reverse=True):
        if line.upper().startswith(k): return VMAP[k]
    return 'other' if line else None

# ---------- per-scene evidence ----------
bucket_by_core = collections.defaultdict(list)
for s in BRES: bucket_by_core[core(s)].append(s)
desk_by_core = collections.defaultdict(list)
for r in DESK: desk_by_core[core(r['scene'])].append(r)
flips_by_core = {core(r['scene_id']): r for r in FLIPS}
_M34 = S + 'l1x/m34_current_twin.tsv'
m34_twin = collections.defaultdict(list)
if os.path.exists(_M34):
    for r in csv.DictReader(open(_M34), delimiter='\t'): m34_twin[core(r['scene_id'])].append(r)
_FS = S + 'l1x/film_settled.tsv'  # 2026-11-13: FILM-stale VALID IDs settled from the film re-export's l1_patched
film_settled = {core(r['scene_id']): r for r in csv.DictReader(open(_FS), delimiter='\t')} if os.path.exists(_FS) else {}
pmres = {}
for f in glob.glob(EV + 'pmres_*.jsonl'):
    for l in open(f):
        if l.strip():
            d = json.loads(l); pmres[core(d['sid'])] = d
rescoredB = set()
for f in glob.glob(EV + 'rs2_*') + glob.glob(EV + 'rsE_*'):
    rescoredB |= {core(l.strip()) for l in open(f) if l.strip()}
scope = {}
for l in open(EV + 'scope_out.txt'):
    p = l.split()
    if len(p) >= 4 and p[2] == 'TAGS': scope[core(p[1])] = set(p[3].split(','))
upright_I = {}
for f in glob.glob(EV + 'up_*.txt'):
    for l in open(f):
        p = l.split()
        if len(p) >= 3: upright_I[core(p[1])] = p[2]
releases = collections.defaultdict(list)
for r in REL: releases[core(r['scene_id'])].append(r)
film = {core(r['scene']): r for r in FILM}
fixes = collections.defaultdict(list)
for r in FIX: fixes[core(r['scene_id'])].append(r)
tri = {core(r['scene']): r for r in TRI}
hr = collections.defaultdict(list)
for r in HR: hr[core(r['scene_id'])].append(r)

def keys_for(i):
    p = P[i]
    return [core(p['scene_id']), core(p['path']), core(i)]
def first(d, ks):
    for k in ks:
        if k in d: return d[k]
    return None
def all_of(d, ks):
    out = []; seen = set()
    for k in ks:
        if k in d and k not in seen:
            seen.add(k); v = d[k]; out += v if isinstance(v, list) else [v]
    return out

def check_tags(sid):
    """data-driven tags from the run's level1_result (fallback when the evaluator scope has no entry)"""
    d = l1res(sid); tags = set()
    if not d: return tags, None
    for c in d.get('checks', []):
        m = c['check'].get('measure'); box = str((c.get('detail') or {}).get('box', ''))
        if m == 'containment' and box.startswith('region'): tags.add('region')
        if 'deformable_points' in box: tags.add('defcont')
        if m == 'upright': tags.add('upright')
        if m == 'mechanism_state': tags.add('mech')
    if d.get('name_map_error'): tags.add('namemap')
    return tags, d

DEFER = ('ea83fcee', '45889e3c', 'GX011587', 'GX011139')
F2F = ('8686', 'd7a1', 'GX011070', '15510', '7ef6', '9e7e', 'GX011078', 'a176', '1e6e', 'ae1b')
F1C_EXTRA = ('019fea70', '8b05e381', 'raw_7543ceea', 'GX011574', '0ebed0ea', '2243fac5', 'd6784057')
RICE = ('01a8c42d', '07fba252', '08dbb2f2', '11ce18cd', '14be2858', '6e9caff2')
LATCH = ('Video_045c', 'e8370f06', '019fe16c-3198-4636-9252-fb969e692a2f_seg_1__t0239')
def idcore(i): return core(i).replace('raw_', 'raw_')
def pref(i, ps):
    c = core(i); c2 = re.sub(r'^openaoe__', '', c)
    return any(c.startswith(x) or c2.startswith(x) or c.startswith('raw_' + x) or ('__' + x) in c for x in ps)

rows = []; rerun_full = []; rerun_rescore = []; stats = collections.Counter()
for i in ids:
    p = P[i]; ks = keys_for(i); cur_sid = p['scene_id']; cur_base = p['path'].rstrip('/').split('/')[-1]
    in_usable = 'y' if p['in_usable_folder'] == 'True' else 'n'
    # ----- released scene version -----
    rels = sorted(all_of(releases, ks), key=lambda r: T(r['time']))
    mat = [r for r in rels if r['fix_type'] not in ('NOTE_DROP',)]
    if rels:
        last = rels[-1]
        h = hashlib.md5(';'.join(sorted(x.split('->')[-1] for x in last['sha256_old_to_new'].split(';'))).encode()).hexdigest()[:12]
        scene_version = f"rel {U(T(last['time']))} {last['fix_type']} md5:{h}"
    else:
        scene_version = 'frozen 2026-11-10 (no release since freeze)'
    last_mat_t = T(mat[-1]['time']) if mat else None
    last_mat_type = mat[-1]['fix_type'] if mat else ''
    # ----- evidence events (time, class, source, detail) -----
    ev = []
    bsids = [s for k in dict.fromkeys(ks) for s in bucket_by_core.get(k, [])]
    # prefer the run whose folder name matches the current scene
    bsids.sort(key=lambda s: (s in (cur_sid, cur_base), T(BRES[s].get('finished')) or T('2000-01-01T00:00:00Z')))
    run_sid = None; run_matches_current = False
    for s in bsids:
        b = BRES[s]; cl = vclass(b.get('verdict_line'))
        if cl is None: continue
        t = T(b.get('finished')) or T(b.get('started'))
        ev.append([t, cl, f'bucket:{s}/result.json', (b.get('verdict_line') or '')[:120], s, 'agent'])
    for r in all_of(desk_by_core, ks):
        cl = vclass(r['verdict']); t = T(r['finished']) or SENT
        if cl: ev.append([t, cl, f"desktop:{r['_f']}:{r['scene']}", (r['doability_l1_first_line'] or '')[:120], r['scene'], 'agent'])
        cv = r.get('corrected_verdict', '').strip()
        if cv:
            if cv.startswith('new_verdict='):
                cj = BCOR.get(r['scene']); tt = T(cj['_t']) if cj and cj.get('_t') else None
                ccl = 'VALID' if cv.endswith('True') else 'goal_invalid'
                det = (cj or {}).get('reason', '')[:160]
                tk = (cj or {}).get('toolkit', '')
                if tt is None: tt = (t or T_UPD)
                ev.append([tt, ccl, f"correction:{r['scene']}/corrected.json(toolkit {tk})", det, r['scene'], 'corr:' + tk])
            else:
                ccl = vclass(cv)
                tt = T_UPD if 're-score 2026-11-13' in cv else ((t or T('2026-11-12T00:00:00Z')).replace(microsecond=1))
                if t and tt <= t: tt = t.replace(microsecond=1) if t.microsecond == 0 else t
                ev.append([tt, ccl, f"desktop corrected_verdict:{r['scene']}", cv[:160], r['scene'], 'corr'])
    for s in bsids:
        cj = BCOR.get(s)
        if cj and cj.get('_t'):
            ccl = 'VALID' if cj.get('new_verdict') else 'goal_invalid'
            ev.append([T(cj['_t']), ccl, f"correction:{s}/corrected.json(toolkit {cj.get('toolkit')})", cj.get('reason', '')[:160], s, 'corr:' + str(cj.get('toolkit'))])
    for m in all_of(m34_twin, ks):  # rebuild orchestrator (l4k) L1 re-run on the CURRENT twin (stale-twin fix)
        ev.append([T(m['utc']), 'VALID' if m['verdict'] == 'GOAL VALID' else (vclass(m['verdict']) or 'other'), f"m34 rerun current twin {m['utc']}", m['verdict'], cur_sid, 'agent'])  # the current twin, by the orchestrator's account
    fs = first(film_settled, ks)
    if fs:  # film agent's own L1 (same goal) on the exact released FILM bundle: counts as a run of the released version
        ev.append([T(fs['release_utc']), 'VALID', f"film_l1_patched:{fs['scene_id']} (written {fs['l1_patched_written_utc']}, sha256 = released bundle)", fs['l1_patched'], fs['scene_id'], 'agent'])
    fl = first(flips_by_core, ks)
    if fl:
        ev.append([T(fl['added_utc']), 'goal_invalid', 'frozen1000_L1_flips_20261113.csv', (fl['reason'] or '')[:160], fl['scene_id'], 'corr:' + REL_H.isoformat()])
    ev = [e for e in ev if e[0] is not None and e[1] is not None]
    ev.sort(key=lambda e: e[0])
    # treat corrections as overriding an agent run that finished within the same second
    if ev:
        best = ev[-1]
        verdict = 'VALID' if best[1] == 'VALID' else 'NOT_VALID'
        fclass = '' if best[1] == 'VALID' else best[1]
        run_t = best[0]; src = best[2]; detail = best[3]; run_sid = best[4]
        run_matches_current = run_sid in (cur_sid, cur_base) or core(run_sid) == core(cur_sid) and not (rels and any(r['fix_type'].startswith(('REBUILD', 'REPOINT')) for r in rels))
    else:
        verdict = 'NOT_RUN'; fclass = ''; run_t = None; src = ''; detail = ''; run_sid = None
    # ----- staleness -----
    stale_reasons = []
    eval_t = run_t
    ck = core(cur_sid)
    if ck in pmres or any(k in pmres for k in ks): eval_t = max(eval_t, T_PM) if eval_t else None
    elif any(k in rescoredB for k in ks) and eval_t: eval_t = max(eval_t, REL_G)
    for e in ev:
        if e[5].startswith('corr:'):
            tk = e[5][5:]
            if tk in TOOLKIT_T and eval_t: eval_t = max(eval_t, TOOLKIT_T[tk]) if TOOLKIT_T[tk] <= e[0] else eval_t
    tags = set(first(scope, ks) or set())
    dtags, l1d = check_tags(run_sid) if run_sid else (set(), None)
    tags |= dtags
    if verdict != 'NOT_RUN':
        if 'region' in tags and eval_t < REL_HOTFIX: stale_reasons.append('evaluator: named-region hotfix after run')
        if 'upright' in tags and eval_t < REL_A: stale_reasons.append('evaluator: Release A upright after run')
        if ('defcont' in tags) and eval_t < REL_C: stale_reasons.append('evaluator: Release B/C deformable containment after run')
        if 'seal' in tags and eval_t < REL_D: stale_reasons.append('evaluator: Release D seal/latch after run')
        if 'namemap' in tags and eval_t < REL_H: stale_reasons.append('evaluator: G/H name map (pose map timed out in run)')
    scene_stale = False; mat_after_types = set()
    if verdict != 'NOT_RUN' and last_mat_t and last_mat_t > run_t:
        fr = first(film, ks)
        mat_after = [r for r in mat if T(r['time']) > run_t]
        mat_after_types = {r['fix_type'] for r in mat_after}
        only_film_ok = False  # 2026-11-13 staleness audit: any release after the run makes it stale (an accepted FILM re-export can change L1, e.g. 31c2d44e fail 5/6 -> PASS 6/6)
        if not only_film_ok:
            scene_stale = True
            stale_reasons.append('scene released after run: ' + ','.join(sorted({r['fix_type'] for r in mat_after})))
    if verdict != 'NOT_RUN' and run_sid and not run_matches_current and rels and any(r['fix_type'].startswith(('REBUILD', 'REPOINT')) for r in rels):
        if not scene_stale: stale_reasons.append('result is for the pre-rebuild/repoint package')
        scene_stale = True
    stale = 'y' if stale_reasons else 'n'
    # ----- detail -----
    fdetail = ''
    if verdict == 'NOT_VALID':
        fdetail = re.sub(r'\s+', ' ', detail).strip()
        r0 = [r for r in all_of(desk_by_core, ks)]
        snip = ' '.join(r.get('toolkit_snippet', '') for r in r0).strip()
        if fclass == 'check_defect' and snip: fdetail = snip
        if l1d and fclass in ('goal_invalid',) and not fdetail:
            fails = [f"{c['check'].get('measure')}({c['check']['args'].get('a')},{c['check']['args'].get('b','')})" for c in l1d['checks'] if not c['pass']]
            fdetail = 'failing: ' + ', '.join(fails[:4])
        fdetail = fdetail.replace('**', '')[:200]
    if verdict == 'NOT_RUN':
        fdetail = 'no L1 result for this ID or its current scene name'
    # ----- owner -----
    owner = None; nxt = ''
    toolkit_suspect = any(r.get('toolkit_suspect') == '1' for r in all_of(desk_by_core, ks))
    hrs = [r for r in all_of(hr, ks)]
    hr_open = [r for r in hrs if r['status'].startswith('open')]
    hr_prog = [r for r in hrs if r['status'].startswith('in progress')]
    tr = first(tri, ks)
    fx = all_of(fixes, ks)
    fr = first(film, ks)
    if pref(i, DEFER):
        owner = 'unassigned'; nxt = 'DEFERRED until after release (user decision); not queued'
    elif pref(i, RICE):
        owner = 'rebuild'; nxt = 'rice rebuild with MPM grains (waiting fixer1 MPM exporter fix); then grain-L1'
    elif core(i).startswith('b0483a1c'):
        owner = 'rebuild'; nxt = 'rebuild with holed bag after fixer1 MPM fix; then L1'
    elif 'GX011103' in core(i):
        owner = 'evaluator'; nxt = 'upright axis sign check (Release I); then re-score'
    elif fl or pref(i, F1C_EXTRA):
        owner = 'fixer1c'
        if fl and any(x in fl['scene_id'] for x in LATCH): nxt = 'latch flip: re-pose the goal (fixer1c), then L1 re-score'
        elif fl: nxt = 'a1 packed-bag family: Isaac drape plan (fixer1c), then L1 re-score'
        elif 'GX011574' in core(i): nxt = 'rebuild exists: fixer1c + grain-L1 run on rebuilt scene'
        else: nxt = 'fixer1c queue (claimed); L1 after fix'
    elif pref(i, F2F):
        owner = 'fixer2f'; nxt = 'fixer2f queue (claimed); L1 after fix'
    elif hr_prog:
        st = hr_prog[0]['status']
        if 'film' in st: owner = 'film'
        elif 'encircles' in st or 'evaluator' in st: owner = 'evaluator'
        else: owner = 'fixer1c'
        nxt = st[:120]
    elif hr_open:
        owner = 'human_review'; nxt = 'decision pending in frozen1000_HUMAN_REVIEW.csv: ' + hr_open[0]['category']
    elif fr and fr['release'] == 'not accepted':
        owner = 'film'; nxt = 'film re-export not accepted: ' + (fr['regression?'] or '')[:80]
    elif tr and tr['route'] == 'c':
        owner = 'rebuild'; nxt = tr['status'][:120]
    if owner is None:
        if verdict == 'VALID':
            needs_l2 = 'Level 2' in detail or (l1d or {}).get('needs_level2_history')
            owner = 'L2'; nxt = 'Level 2 (history checks pending)' if needs_l2 else 'proceed to Level 2'
        elif verdict == 'NOT_VALID' and fclass == 'check_defect' and toolkit_suspect:
            owner = 'evaluator'; nxt = 'evaluator-code root cause (toolkit_suspect): fix measure, then re-score'
        elif verdict == 'NOT_VALID':
            owner = 'unassigned'; nxt = 'fix queue (frozen1000_fix_queue.csv)'
        else:
            owner = 'unassigned'; nxt = ''
    up = first(upright_I, ks)
    # ----- rerun routing -----
    rr = ''
    if verdict == 'NOT_RUN' or stale == 'y':
        if owner in ('rebuild', 'fixer1c', 'fixer2f', 'film', 'human_review') or pref(i, DEFER) or p['exists'] != 'True':
            rr = ''
            nxt = (nxt + '; ' if nxt else '') + 'L1 re-run after the owner releases the fix'  # waits on rebuild / deferred
        elif scene_stale and verdict != 'NOT_RUN' and mat_after_types and mat_after_types <= {'ZERO-MARGIN', 'EXPORTER', 'EXPORTER-stick', 'COMPONENTS', 'FILM', 'NOTE_DROP'} and run_matches_current:
            rr = 'rescore'
        elif verdict == 'NOT_RUN' or scene_stale:
            rr = 'full'
        else:
            rr = 'rescore'
        if rr == 'rescore' and i in L1X2: rr = 'full'  # queued for a full agent re-run (l1x2) by the coordinator
        if rr == 'full': rerun_full.append(cur_sid)
        if rr == 'rescore': rerun_rescore.append(run_sid or cur_sid)
        lab = {'full': 'L1 re-run (agent feeder, new goal) queued via coordinator', 'rescore': 'saved-goal L1 re-score by evaluator (H)', '': ''}[rr]
        if lab: nxt = (lab + ('; then ' + nxt if nxt and owner not in ('L2',) else '')) if owner in ('L2', 'unassigned') else (nxt + '; ' + lab)
    if up and owner != 'evaluator':
        nxt = (nxt + '; ' if nxt else '') + f'Release I upright ({up}) re-score by evaluator'
    if 'film' in last_mat_type.lower() and stale == 'n' and fr:
        pass
    rows.append(dict(_scene_stale=scene_stale, id=i, nas_path=p['path'], in_usable=in_usable, scene_version=scene_version, l1_verdict=verdict,
                     l1_run_utc=U(run_t), l1_source=src, stale=stale, stale_reason='; '.join(stale_reasons),
                     failure_class=fclass if verdict == 'NOT_VALID' else '', failure_detail=fdetail, owner_now=owner,
                     next_action=nxt, _rr=rr, _cur=cur_sid, _run_sid=run_sid or '', _matched_desk=bool(all_of(desk_by_core, ks))))

def md_text(sid):
    f = B + sid + '/doability/DOABILITY_L1.md'
    try: return open(f, errors='replace').read()
    except Exception: return ''
def md_reason(t):
    ls = [l.strip() for l in t.splitlines()]
    out = []
    for l in ls[1:]:
        if not l or l.startswith('#') or l.startswith('```'): continue
        out.append(l)
        if len(' '.join(out)) > 220: break
    s = re.sub(r'[*`]', '', ' '.join(out))
    s = re.sub(r'\s+', ' ', s)
    m = re.match(r'(.{40,220}?[.;:])\s', s + ' ')
    return (m.group(1) if m else s[:220])
for r in rows:
    if r['l1_verdict'] != 'NOT_VALID': continue
    sid = r['_run_sid']; t = md_text(sid) if sid else ''
    r['_md'] = t
    if t and (len(r['failure_detail']) < 40 or r['failure_detail'].upper().startswith(('CHECK DEFECT', 'SCENE DEFECT', 'NOT SHOWN', 'NOT APPLICABLE'))):
        rr = md_reason(t)
        if rr: r['failure_detail'] = rr[:220]

EVAL_RX = re.compile(r"(doab_eval|the toolkit|toolkit'?s|level1\.py)[^.\n]{0,160}?(ignor|does not read|doesn't read|never reads|not handle|only reads|does not support|doesn't support|cannot measure|not implemented|reads inline regions only|has no )", re.I)
FAM = [
    ('mech-unmeasurable(adhesive/peel/stamp)', None, r"mechanism_state\([^)]*\) ?==? ?.?(stuck|peeled|stamped\w*).{0,40}(cannot|can't) be measured|(stuck|peeled)\W{0,3} cannot be measured"),
    ('toner-seat-mated-pose', None, r'toner'),
    ('screw-threaded-state', None, r'\b(screw\w*|threaded|fastener|nut)\b'),
    ('mated-poses-overlap', None, r'mated poses?.{0,60}(overlap|interpenetrat)|(overlap|interpenetrat)\w*.{0,60}mated pose'),
    ('film-rule-goal-invalid', 'goal_invalid', r'(film|pocket|bag)'),
    ('film-peel-bonded', None, r'protective film|peel'),
    ('bag-seal-not-modelled', None, r'\bseal(ed)?\b.{0,40}(no seal|not modelled|has no)|has no seal'),
    ('eval-args', None, r"(doab_eval|toolkit)[^.\n]{0,160}?(ignor|does not read|doesn't read|never reads|only reads|not support|doesn't support)"),
    ('NA-holds-at-start', 'not_applicable', r'already holds at the start'),
    ('NA-no-numeric', 'not_applicable', r'no numeric checks'),
    ('film-bag-pouch', None, r'\b(bag|bags|pouch|film|sachet|ziploc|envelope)\b'),
    ('band-rope-cable', None, r'\b(rubber.?bands?|bands?|rope|cable|cord|string|strap|hair.?ties?|lace|wire)\b'),
    ('plug-snap-joint', None, r'\b(plug|plugged|socket|snap|snapped|mated|weld|hinge|latch|latched|lid|screw|screwed|seal|sealed|clasp|buckle|zip|zipper|button|switch|press(ed)?|stamp\w*|mechanism_state)\b'),
    ('cloth-sheet-paper', None, r'\b(towel|cloth|sheet|sheets|paper|tissue|fabric|tag stack|napkin|garment|shirt)\b'),
    ('grain-liquid', None, r'\b(grain|rice|liquid|fluid|mpm|particle|powder|fill_fraction)\b'),
    ('compartment-onedge', None, r'\b(compartment|on edge|on-edge|organizer|tray slot)\b'),
    ('region-box-origin', None, r'(origin|one box|share one region|region|xy_ranges|threshold|box centred)'),
    ('collider-penetration', None, r'(collider|collision|interpenetrat|overlap|penetrat|filters collisions)'),
    ('history-handsclear', None, r'(hands_clear|history|ever_held|sequence|Level 2)'),
    ('stacking-support', None, r'\b(stack|stacked|on top|ontop|support)\b'),
]
def family(r):
    txt = r['failure_detail'] + '\n' + (r.get('_md') or '')[:700]
    for name, cls, rx in FAM:
        if cls and r['failure_class'] != cls: continue
        if re.search(rx, txt, re.I): return name
    return 'misc'
for r in rows:
    if r['l1_verdict'] == 'NOT_VALID':
        r['_fam'] = family(r)
        r['_evalroot'] = r['failure_class'] == 'check_defect' and (r['owner_now'] == 'evaluator' or bool(EVAL_RX.search((r.get('_md') or '')[:3000])) or r['_fam'] == 'eval-args')
        r['_evalroot'] = r['_evalroot'] or (r['failure_class'] == 'check_defect' and r['_fam'].startswith('mech-unmeasurable'))
        r['failure_detail'] = re.sub(r'#+\s*', '', r['failure_detail']).strip()
        if r['_evalroot'] and r['owner_now'] == 'unassigned':
            r['owner_now'] = 'evaluator'
            r['next_action'] = r['next_action'].replace('fix queue (frozen1000_fix_queue.csv)', 'evaluator-code root cause: fix measure, then re-score')
EFF = {'check_defect': 'S', 'not_applicable': 'M', 'goal_invalid': 'M', 'not_shown': 'M', 'scene_defect': 'M', 'other': 'M'}
L_FAMS = ('film-bag-pouch', 'band-rope-cable', 'plug-snap-joint', 'cloth-sheet-paper', 'grain-liquid')
def effort(r):
    e = EFF.get(r['failure_class'], 'M')
    if r['_fam'] in L_FAMS and r['failure_class'] in ('scene_defect', 'not_shown', 'goal_invalid'): e = 'L'
    if r['failure_class'] == 'check_defect' and r['_fam'] in L_FAMS: e = 'M'
    return e


# --- evaluator triage 2026-11-13 (a61367a): not evaluator fixes -> back to fixers ---
HANDBACK = {
 'caryx__EM1-0369': ('task-cylinder-inline-region', 'S', 'cylinder inline region: task should use a box region (evaluator: not an evaluator fix)'),
 'egoinfinity__GX011062_3357891e9a1b': ('task-history-check(hausdorff coverage)', 'M', 'checks genuinely describe history (directed Hausdorff coverage): rewrite as L1 end-state or move to L2 (evaluator: not an evaluator fix)'),
 'egoinfinity__GX011566_faf9b88ebaad': ('lever-relpose-switch-definition', 'M', 'lever rel_pose semantics: check the scene switch definition (evaluator: not an evaluator fix)'),
 'openaoe__raw_019ffdd5-92ec-46aa-9205-9e3f86f5b2d4_seg_4': ('particle-sets-missing(re-export 791772fd)', 'M', 'named particle sets missing from bundle: re-export with usd_export 791772fd'),
}
for _s in ('egoinfinity__GX011526_83140aaf8abb', 'egoinfinity__raw_6dd48be2ef98', 'openaoe__raw_019fd698-bdf7-4fcd-85e1-df3fc2f4b7bf_seg_3__t0139',
           'openaoe__raw_019ff073-32ae-426d-81d2-a732752327e3_seg_1__t0052', 'openaoe__raw_019ff5d0-068f-40cb-bc07-091d1ef5735c_seg_2__t0000',
           'openaoe__raw_150570_seg_3__t0055', 'reka__76c672b0-412d-4b36-ab5e-28b985c542ea__t0370'):
    HANDBACK[_s] = ('stick-peel-stamp-no-bond(exporter)', 'L', 'stick/peel state has no joint, attachment or controller in the export (0-bond): exporter/scene fix (evaluator: not an evaluator fix)')
REL_I = T('2026-11-13T18:55:00Z')  # doab_eval f2e5e8bc live (evaluator message)
for r in rows:
    key = r['_run_sid'] if r['_run_sid'] in HANDBACK else (r['_cur'] if r['_cur'] in HANDBACK else None)
    if key and r['l1_verdict'] == 'NOT_VALID' and r['owner_now'] == 'evaluator':
        fam, eff, why = HANDBACK[key]
        r['owner_now'] = 'unassigned'; r['_fam'] = fam; r['_eff_override'] = eff; r['_evalroot'] = False
        r['next_action'] = 'fix queue (frozen1000_fix_queue.csv): ' + why
    if 'Release I upright' in r['next_action'] and r['stale'] == 'n':
        r['stale'] = 'y'
        r['stale_reason'] = (r['stale_reason'] + '; ' if r['stale_reason'] else '') + 'evaluator: Release I upright axes (f2e5e8bc) live after run'
        r['next_action'] = r['next_action'].replace('Release I upright', 'Release I (live) upright')
        if not r['_rr'] and r['owner_now'] in ('L2', 'unassigned', 'evaluator'): r['_rr'] = 'rescore'

if __name__ == '__main__' and '--write' in sys.argv:
    # fix queue
    q = [r for r in rows if r['l1_verdict'] == 'NOT_VALID' and r['owner_now'] == 'unassigned' and not r['next_action'].startswith('DEFERRED')]
    for r in q:
        r['_qfam'] = r['_fam']
        r['_qdet'] = ('[STALE: scene changed after L1, re-run first] ' if r['_scene_stale'] else ('[STALE: evaluator re-score pending] ' if r['stale'] == 'y' else '')) + r['failure_detail']
    q.sort(key=lambda r: (r['_qfam'], r['failure_class'], r['id']))
    out = os.path.expanduser('~/Desktop/frozen1000_fix_queue.csv')
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(out), prefix='.frozen1000_fix_queue.', suffix='.tmp')
    with os.fdopen(fd, 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['id', 'family', 'failure_class', 'failure_detail', 'est_effort', 'claimed_by'])
        for r in q: w.writerow([r['id'], r['_qfam'], r['failure_class'], r['_qdet'][:240], r.get('_eff_override') or effort(r), ''])
    os.chmod(tmp, 0o664); os.replace(tmp, out)
    print('wrote', out, len(q))
    # rerun + evaluator lists
    with open(S + 'recon/rerun_full_agent.txt', 'w') as f:
        for r in rows:
            if r['_rr'] == 'full': f.write(f"{r['_cur']}\t{r['id']}\t{r['l1_verdict']}\t{r['stale_reason'] or 'NOT_RUN'}\n")
    with open(S + 'recon/rerun_rescore_savedgoal.txt', 'w') as f:
        for r in rows:
            if r['_rr'] == 'rescore': f.write(f"{r['_run_sid'] or r['_cur']}\t{r['id']}\t{r['l1_verdict']}\t{r['stale_reason']}\n")
    with open(S + 'recon/evaluator_rootcause_checkdefects.txt', 'w') as f:
        for r in rows:
            if r.get('_evalroot'): f.write(f"{r['_run_sid'] or r['_cur']}\t{r['id']}\t{r['_fam']}\t{r['failure_detail'][:200]}\n")

if __name__ == '__main__' and '--write' in sys.argv:
    out = os.path.expanduser('~/Desktop/frozen1000_L1_STATUS.csv')
    cols = ['id', 'nas_path', 'in_usable', 'scene_version', 'l1_verdict', 'l1_run_utc', 'l1_source', 'stale', 'stale_reason',
            'failure_class', 'failure_detail', 'owner_now', 'next_action']
    with open(os.path.expanduser('~/Desktop/.frozen1000_L1_STATUS.csv.lock'), 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(out), prefix='.frozen1000_L1_STATUS.', suffix='.tmp')
        with os.fdopen(fd, 'w', newline='') as f:
            w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
        os.chmod(tmp, 0o664); os.replace(tmp, out)
        fcntl.flock(lk, fcntl.LOCK_UN)
    print('wrote', out, len(rows))

