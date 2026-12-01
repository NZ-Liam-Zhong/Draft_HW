"""release_usdapatch.py S SID STAGE BASE_MD5 API_PRIM HOST_PRIM HOUSING [--apply] : "usda-patch" route (2026-11-20, 019ff5d7 seg_2 / __fxlabel2).
Replaces ONLY isaac/scene.usda with the staged one when the change is exactly the attachment-filter edit:
  on API_PRIM:  apiSchemas gains "PhysicsFilteredPairsAPI" (existing entries kept in order; or a new list with only it)
                + one added `[prepend] rel physics:filteredPairs = <...>` whose targets all equal HOUSING;
  on HOST_PRIM: rss host_filter = "HOUSING", either as an attribute line `... rss:host_filter = "HOUSING"` or as
                customData = { dictionary rss = { string host_filter = "HOUSING" } }.
  A prim without a metadata block may gain one: its def line gains ' (' and one ')' closes it. API_PRIM may equal HOST_PRIM.
Anything else (other prims, removed/changed lines, other attributes/keys, other values) -> refuse.
Gates: ACCEPTED non-empty, no HOLD, VERIFY PASS, not on block_prefix; NAS isaac/scene.usda md5 == BASE_MD5; staged usda (staged_isaac/ or isaac/)
md5 == VERIFY usda md5 (scene_usda_md5 / bundle_ / staged_ variants); structural diff as above. Write: delta backup, RELEASE_LOG row
'USDA_PATCH (attfilter)' old->new md5, release index row. Release lock + HOLD_ALL guard. Offline test: --test OLD NEW API_PRIM HOST_PRIM HOUSING."""
import datetime, fcntl, hashlib, json, os, re, subprocess, sys, tempfile
md5 = lambda b: hashlib.md5(b).hexdigest()
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
PRIM_RE = re.compile(r'^\s*(def|over|class)\s+(?:\w+\s+)?"([^"]+)"')
API_RE = re.compile(r'^(\s*prepend apiSchemas = )\[(.*)\]\s*$')
def prim_of_lines(lines):
    """prim path per line; metadata lines between a def line and its body '{' belong to that prim; dict blocks ('x = {') are not prims."""
    out, stack, pending, md = [], [], None, 0
    path = lambda: '/' + '/'.join([x for x in stack if x != '#'] + ([pending] if pending else []))
    for ln in lines:
        m = PRIM_RE.match(ln); s = ln.strip()
        if m: pending = m.group(2); out.append(path()); continue
        if s == '{' and pending is not None and md == 0: stack.append(pending); pending = None; out.append(path()); continue
        if s.endswith('{'):
            stack.append('#'); md += 1 if pending else 0; out.append(path()); continue
        if s.startswith('}'):
            out.append(path())
            if stack and stack.pop() == '#' and pending: md -= 1
            continue
        out.append(path())
    return out
def hunks(a_path, b_path):
    """(i1, i2, j1, j2) 0-based half-open ranges from `diff` (fast on 100k-line files)."""
    r = subprocess.run(['diff', a_path, b_path], capture_output=True, text=True)
    if r.returncode not in (0, 1): raise SystemExit('diff failed')
    out = []
    for m in re.finditer(r'(?m)^(\d+)(?:,(\d+))?([acd])(\d+)(?:,(\d+))?$', r.stdout):
        a1, a2, op, b1, b2 = int(m[1]), int(m[2] or m[1]), m[3], int(m[4]), int(m[5] or m[4])
        if op == 'a': out.append((a1, a1, b1 - 1, b2))
        elif op == 'd': out.append((a1 - 1, a2, b1, b1))
        else: out.append((a1 - 1, a2, b1 - 1, b2))
    return out
def check(a_path, b_path, api_prim, host_prim, housing):
    a, b = open(a_path).read().splitlines(), open(b_path).read().splitlines()
    pa = prim_of_lines(a); pb = prim_of_lines(b)
    norm = lambda p: '/' + p.strip('/'); api_prim, host_prim = norm(api_prim), norm(host_prim)
    keys = ('api', 'rel', 'host', 'paren', 'close', 'cd_open', 'rss_open', 'brace')
    got = {api_prim: dict.fromkeys(keys, 0), host_prim: dict.fromkeys(keys, 0)}; bad = []
    hq = f'"{housing}"'
    for i1, i2, j1, j2 in hunks(a_path, b_path):
        rem, add = a[i1:i2], b[j1:j2]
        where = {pa[i] for i in range(i1, i2)} | {pb[j] for j in range(j1, j2)}
        if len(where) != 1 or not where <= {api_prim, host_prim}: bad.append(f'change outside the 2 prims: {sorted(where)[:3]}'); continue
        P = where.pop(); g = got[P]; add = list(add)
        if len(rem) > 1: bad.append(f'{P}: {len(rem)} lines removed/changed'); continue
        if rem:
            r = rem[0]; mr = API_RE.match(r); ok = False
            if PRIM_RE.match(r) and r.rstrip() + ' (' in add: add.remove(r.rstrip() + ' ('); g['paren'] += 1; ok = True
            elif mr:
                for x in add:
                    mx = API_RE.match(x)
                    if mx and mx.group(1) == mr.group(1):
                        lo = [t.strip() for t in mr.group(2).split(',') if t.strip()]; ln = [t.strip() for t in mx.group(2).split(',') if t.strip()]
                        if ln in (lo + ['"PhysicsFilteredPairsAPI"'], ['"PhysicsFilteredPairsAPI"'] + lo): g['api'] += 1; add.remove(x); ok = True; break
            if not ok: bad.append(f'{P}: changed line not allowed: {r.strip()[:80]}'); continue
        for x in add:
            s = x.strip()
            if s == 'prepend apiSchemas = ["PhysicsFilteredPairsAPI"]': g['api'] += 1
            elif re.match(r'^(custom\s+|uniform\s+|prepend\s+)?rel physics:filteredPairs\s*=', s):
                tg = re.findall(r'<([^>]*)>', s)
                if tg and all(t == housing for t in tg): g['rel'] += 1
                else: bad.append(f'{P}: filteredPairs targets {tg} != [{housing}]')
            elif re.match(r'^(custom\s+)?(uniform\s+)?\w+\s+rss:host_filter\s*=\s*' + re.escape(hq) + r'$', s): g['host'] += 1
            elif s == 'customData = {': g['cd_open'] += 1
            elif s == 'dictionary rss = {': g['rss_open'] += 1
            elif s == f'string host_filter = {hq}': g['host'] += 1
            elif s == '}': g['brace'] += 1
            elif s == ')': g['close'] += 1
            else: bad.append(f'{P}: unexpected added line: {s[:80]}')
    exp = {api_prim: dict.fromkeys(keys, 0), host_prim: dict.fromkeys(keys, 0)}
    exp[api_prim]['api'] += 1; exp[api_prim]['rel'] += 1; exp[host_prim]['host'] += 1
    h = got[host_prim]
    if h['cd_open'] or h['rss_open'] or h['brace']: exp[host_prim]['cd_open'] += 1; exp[host_prim]['rss_open'] += 1; exp[host_prim]['brace'] += 2
    for P in exp: exp[P]['close'] = exp[P]['paren'] = got[P]['paren'] if got[P]['paren'] == 1 else 0
    for P in exp:
        if got[P] != exp[P]: bad.append(f'{P}: edits {dict((k, v) for k, v in got[P].items() if v)} != expected {dict((k, v) for k, v in exp[P].items() if v)}')
    return bad
if __name__ == '__main__' and sys.argv[1] == '--test':
    o, n, ap, hp, h = sys.argv[2:7]; r = check(o, n, ap, hp, h); print('OK' if not r else 'REFUSE ' + '; '.join(r[:5])); sys.exit(1 if r else 0)
S, sid, stage, BASE, API_PRIM, HOST_PRIM, HOUSING = sys.argv[1:8]; APPLY = '--apply' in sys.argv
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'; F = f'gs://rss-frozen1000-sync/fixes_staged/{stage}'
lk = open(f'{S}/.release.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX)
if os.path.exists(f'{S}/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import delta as _delta
def die(m): print('HOLD USDA_PATCH', sid, m); sys.exit(2)
cat = lambda p: subprocess.run(['gcloud', 'storage', 'cat', p], capture_output=True)
if any(sid.startswith(x) or sid.split('__', 1)[-1].startswith(x) for x in open(f'{S}/block_prefix.txt').read().split()): die('on block_prefix')
d = f'{N}/{sid}'; acc = cat(f'{F}/ACCEPTED'); ver = cat(f'{F}/VERIFY.json')
if acc.returncode or not acc.stdout.strip(): die('ACCEPTED missing or empty')
if cat(f'{F}/HOLD').returncode == 0: die('HOLD file present')
try: v = json.loads(ver.stdout or b'{}')
except Exception: die('VERIFY.json unreadable')
if v.get('verdict') != 'PASS': die(f"VERIFY verdict {v.get('verdict')!r} != PASS")
nu = cat(f'{F}/staged_isaac/scene.usda'); src = 'staged_isaac/scene.usda'
if nu.returncode: nu = cat(f'{F}/isaac/scene.usda'); src = 'isaac/scene.usda'
if nu.returncode: die('staged scene.usda missing (staged_isaac/ or isaac/)')
vm = v.get('scene_usda_md5') or v.get('bundle_scene_usda_md5') or v.get('staged_scene_usda_md5') or (v.get('level1') or {}).get('bundle_scene_usda_md5')
if not vm or md5(nu.stdout) != vm: die(f'staged usda {md5(nu.stdout)[:8]} != VERIFY usda md5 {str(vm)[:8]}')
ob = open(f'{d}/isaac/scene.usda', 'rb').read()
if not md5(ob).startswith(BASE): die(f'NAS scene.usda {md5(ob)[:8]} != base {BASE[:8]}')
_to = tempfile.mkdtemp(prefix='usdachk_', dir=S); open(f'{_to}/old.usda', 'wb').write(ob); open(f'{_to}/new.usda', 'wb').write(nu.stdout)
bad = check(f'{_to}/old.usda', f'{_to}/new.usda', API_PRIM, HOST_PRIM, HOUSING); os.remove(f'{_to}/old.usda'); os.remove(f'{_to}/new.usda'); os.rmdir(_to)
if bad: die('diff not the attfilter edit: ' + '; '.join(bad[:5]))
print(f'{sid}: scene.usda {md5(ob)[:8]} -> {md5(nu.stdout)[:8]} ({src}): API+rel on {API_PRIM}, host_filter on {HOST_PRIM}, nothing else')
if not APPLY: print('DRY-RUN OK'); sys.exit(0)
t = tempfile.NamedTemporaryFile(dir=S, prefix='usda_', delete=False); t.write(nu.stdout); t.close()
ov = {'isaac/scene.usda': t.name}; pl = _delta.plan(d, ov)
tag = next(x for x in ('.pre_usdapatch_20261120', '.pre_usdapatch2_20261120', '.pre_usdapatch3_20261120') if not os.path.exists(d + x))
_delta.apply(d, ov, d + tag, pl, 'USDA_PATCH', die); os.remove(t.name)
row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), sid, 'USDA_PATCH (attfilter)', 'isaac/scene.usda',
       f'isaac/scene.usda md5 {md5(ob)}->{md5(nu.stdout)}; PhysicsFilteredPairsAPI + physics:filteredPairs -> {HOUSING} on {API_PRIM}; rss host_filter on {HOST_PRIM}', d + tag]
lo = open(LOG, newline='').read(); open(LOG + '.tmp_release', 'w', newline='').write(lo + '\t'.join(row) + '\n'); os.replace(LOG + '.tmp_release', LOG)
lk.close()  # release_index takes the lock itself if needed
r = subprocess.run(['nice', '-n', '19', 'python3', '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'release_index.py'), S, '--sid', sid], capture_output=True, text=True)
print('RELEASED USDA_PATCH', sid, '| index rc', r.returncode)
