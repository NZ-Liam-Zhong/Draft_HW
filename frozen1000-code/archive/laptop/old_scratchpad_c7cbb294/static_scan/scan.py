"""Static defect-pattern scan of the frozen-1000 benchmark (no simulation, no GPU, no API calls). Reads the NAS only.

    venv/bin/python scan.py [--only substr,substr] [--workers 8]
"""
import csv, json, math, os, re, subprocess, sys, time, traceback
from multiprocessing import Pool
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
WORK = HERE / 'work'
CACHE = HERE / 'cache'
PY = str(HERE / 'venv' / 'bin' / 'python')
CSV_IN = Path.home() / 'Desktop' / 'frozen1000_paths.csv'
THIN_M = 0.03
FOLD_PREV = {}
if (Path(__file__).resolve().parent / 'results_run1.json').exists() and os.environ.get('FOLD_CACHE', '1') == '1':
    for _o, _d, _i in json.loads((Path(__file__).resolve().parent / 'results_run1.json').read_text()):
        if _o.get('status') == 'ok' and _i.get('format') == 'rss' and 'folded_sheet' in _o:
            FOLD_PREV[_o['scene_id']] = (_o['folded_sheet'], _d.get('folded_sheet', ''), _i.get('n_folded_flat', ''))
FLAGS = ['film_bag', 'film_into', 'folded_sheet', 'static_mech', 'aabb_concave', 'cavity_in_notes',
         'zero_margin_region', 'region_overlap', 'held_goal', 'device_logic', 'missing_mech_names']

BAGISH = re.compile(r'bag|sleeve|pouch|mailer|packet|envelope|film|wrap|parcel|sack|liner|cover', re.I)
CONTAINERISH = re.compile(r'container|tray|box|bin|bowl|case|cup|mug|pan|basket|crate|drawer|carton|pot|bucket|jar|'
                          r'dish|tub|holder|rack|channel|sleeve|caddy|shell|hollow|tube|pipe|socket|bay|housing|cabinet', re.I)
SOFT_CTORS = {'paper', 'bag', 'sheet', 'cloth', 'sponge', 'dough', 'foam', 'rope', 'rod', 'band', 'cable', 'towel',
              'tissue', 'ClothSpec', 'garment', 'membrane', 'soft', 'volume', 'shell_soft', 'grains', 'mpm'}
MECH_CTORS = {'snap', 'screw', 'button', 'seal', 'latch', 'join', 'switch', 'stick', 'knob', 'dial', 'motor',
              'drill', 'slider', 'lock', 'toggle', 'trigger', 'timer', 'device'}
DEVICE_CLS = re.compile(r'device|drill|motor|machine|switch|button|press|timer|controller|appliance|power|knob|dial', re.I)
SUPPORT_CTORS = {'slab', 'box', 'StaticSpec', 'post', 'cylinder'}


# ------------------------------------------------------------------------------------------------ helpers
def fnum(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else None


def vec(v, n=3):
    if isinstance(v, (list, tuple)) and len(v) >= n and all(fnum(x) is not None for x in v[:n]):
        return [float(x) for x in v[:n]]
    return None


def obj_volume_ratio(path):
    """solidity: |mesh volume| / convex-hull volume of an OBJ mesh (None if unreadable)."""
    try:
        V, F = [], []
        with open(path, errors='ignore') as f:
            for ln in f:
                if ln.startswith('v '):
                    V.append([float(x) for x in ln.split()[1:4]])
                elif ln.startswith('f '):
                    idx = [int(t.split('/')[0]) for t in ln.split()[1:]]
                    idx = [i - 1 if i > 0 else len(V) + i for i in idx]
                    for k in range(1, len(idx) - 1):
                        F.append((idx[0], idx[k], idx[k + 1]))
        if not V or not F:
            return None
        V = np.asarray(V); F = np.asarray(F)
        a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
        vol = abs(np.einsum('ij,ij->i', a, np.cross(b, c)).sum() / 6.0)
        from scipy.spatial import ConvexHull
        hull = ConvexHull(V).volume
        return vol / hull if hull > 0 else None
    except Exception:
        return None


def fold_scan(usda_path):
    """{mesh: (max_rest_crease_deg, has_rest_bend)} for surface deformables (filmtest/check_fold.py logic)."""
    s = open(usda_path, errors='ignore').read()
    out = {}

    def arr(blk, key, n):
        j = blk.index(key); k = blk.index("\n", j)
        return np.array([tuple(map(float, m)) for m in
                         re.findall(r"\(([^,()]+)" + r", ([^,()]+)" * (n - 1) + r"\)", blk[j:k])])

    def maxdih(p, tri):
        nrm = np.cross(p[tri[:, 1]] - p[tri[:, 0]], p[tri[:, 2]] - p[tri[:, 0]])
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-18)
        e = np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1)
        f = np.tile(np.arange(len(tri)), 3)
        o = np.lexsort((e[:, 1], e[:, 0])); e, f = e[o], f[o]
        same = np.all(e[1:] == e[:-1], axis=1)
        a, b = f[:-1][same], f[1:][same]
        if len(a) == 0:
            return 0.0
        return float(np.degrees(np.arccos(np.clip(np.sum(nrm[a] * nrm[b], axis=1), -1, 1))).max())

    for m in re.finditer(r'def Mesh "([^"]+)" \(\n\s*prepend apiSchemas = \[[^\]]*OmniPhysicsSurfaceDeformableSimAPI', s):
        end = s.find("\n        }\n", m.start())
        blk = s[m.start(): end if end > 0 else m.start() + 50_000_000]
        try:
            p = arr(blk, "omniphysics:restShapePoints", 3)
            tri = arr(blk, "omniphysics:restTriVtxIndices", 3).astype(int)
            out[m.group(1)] = (maxdih(p, tri), 'restShapeDefault' in blk)
        except Exception:
            out[m.group(1)] = (None, 'restShapeDefault' in blk)
    return out


def stub_scene(scene_id, twin):
    """Run stubexec on a local copy of the twin's .py files (other entries symlinked read-only)."""
    cache = CACHE / f'{scene_id}.stub.json'
    if cache.exists():
        return json.loads(cache.read_text())
    loc = WORK / scene_id
    if loc.exists():
        subprocess.run(['rm', '-rf', str(loc)])
    loc.mkdir(parents=True)
    for e in os.listdir(twin):
        src = twin / e
        if e.endswith('.py') and src.is_file():
            (loc / e).write_bytes(src.read_bytes())
        elif e not in ('run', '.DS_Store'):
            os.symlink(src, loc / e)
    out = loc.parent / f'{scene_id}.json'
    try:
        r = subprocess.run([PY, '-I', str(HERE / 'stubexec.py'), str(loc), str(out)], capture_output=True,
                           timeout=60, cwd=str(loc))
        res = json.loads(out.read_text()) if out.exists() else {'error': f'no output rc={r.returncode} '
                                                                           f'{r.stderr.decode()[-200:]}', 'recs': [], 'adds': []}
    except subprocess.TimeoutExpired:
        res = {'error': 'timeout', 'recs': [], 'adds': []}
    CACHE.mkdir(exist_ok=True)
    cache.write_text(json.dumps(res))
    return res


def rec_name(r):
    n = r['kw'].get('name')
    if isinstance(n, str):
        return n
    a = r.get('args') or []
    if a and isinstance(a[0], str):
        return a[0]
    return None


# ------------------------------------------------------------------------------------------------ scan one
def scan_rss(row, sdir, entries):
    res = {f: 0 for f in FLAGS}
    det = {}
    twin = sdir / 'twin'
    if not (twin / 'scene.py').exists():
        return {f: 'unknown' for f in FLAGS}, {'all': 'no twin/scene.py'}, {}
    task = json.loads((twin / 'task.json').read_text()) if (twin / 'task.json').exists() else {}
    checks = ((task.get('success') or {}).get('checks')) or []
    notes = task.get('notes') or ''
    notes = notes if isinstance(notes, str) else json.dumps(notes)
    final_txt = ' '.join(map(str, task.get('final_state') or []))
    # bundle
    bundle = None
    for cand in ['isaac'] + sorted(e for e in entries if e.endswith('__isaac')):
        if cand in entries and (sdir / cand / 'manifest.json').exists():
            bundle = sdir / cand; break
    man = json.loads((bundle / 'manifest.json').read_text()) if bundle else None
    stub = stub_scene(row['scene_id'], twin)
    info = {'bundle': bundle.name if bundle else '', 'stub_error': stub.get('error') or '', 'n_checks': len(checks)}

    recs = stub.get('recs') or []
    by_name = {}
    for r in recs:
        n = rec_name(r)
        if n and r['ctor'] not in ('CameraSpec', 'Finish', 'JointSpec', 'backend', 'coupler', 'CollisionSpec'):
            by_name.setdefault(n, r)
    regions = {}
    for r in recs:
        if r['ctor'] == 'RegionSpec' and isinstance(r['kw'].get('name'), str):
            regions[r['kw']['name']] = r['kw']
    # regex fallback for regions if the stub failed
    src = (twin / 'scene.py').read_text(errors='ignore')
    for m in re.finditer(r"RegionSpec\(\s*name\s*=\s*['\"]([^'\"]+)['\"]", src):
        regions.setdefault(m.group(1), {'name': m.group(1), '_regex': True})
    cavities = {n for n, r in by_name.items() if r['kw'].get('cavity') is not None}
    cavities |= set(re.findall(r"name\s*=\s*['\"]([^'\"]+)['\"][^\n]*\n?[^\n]*cavity\s*=", src))

    soft = {n for n, r in by_name.items() if r['ctor'] in SOFT_CTORS or 'cloth' in r['ctor'].lower()
            or 'paper' in r['ctor'].lower() or 'bag' in r['ctor'].lower()}
    cloth = {}
    if man:
        cloth = {k.rsplit('/', 1)[-1]: v for k, v in (man.get('cloth') or {}).items()}
        soft |= set(cloth) | set((man.get('rods') or {}).keys())
    mech_names = {m.get('name') for m in (man or {}).get('mechanisms') or []}
    body_poses = (man or {}).get('body_poses_xyz_xyzw') or {}

    # 1. film_bag / film_into
    if man is None:
        res['film_bag'] = res['film_into'] = res['folded_sheet'] = 'unknown'
        det['film_bag'] = 'no isaac manifest'
    else:
        if cloth:
            res['film_bag'] = 1
            bag = sorted(n for n in cloth if BAGISH.search(n))
            det['film_bag'] = f'{len(cloth)} surface deformables ({len(bag)} bag-like: {",".join(bag[:4])})'
        info['n_surface_deformables'] = len(cloth)
        info['n_baglike'] = sum(1 for n in cloth if BAGISH.search(n))
        hits = []
        for c in checks:
            a, b = (c.get('args') or {}).get('a'), (c.get('args') or {}).get('b')
            if c.get('measure') not in ('containment', 'height'):
                continue
            tgt = b
            if isinstance(b, str) and b in regions and isinstance(regions[b].get('frame'), str):
                tgt = regions[b]['frame'] or b
            if isinstance(tgt, str) and tgt in cloth and isinstance(a, str) and a not in soft:
                hits.append(f"{c['measure']}({a},{b})")
        if hits:
            res['film_into'] = 1
            det['film_into'] = '; '.join(sorted(set(hits))[:4])

    # 2. folded_sheet
    prev = FOLD_PREV.get(row['scene_id'])
    if man is not None and cloth and prev is not None:
        res['folded_sheet'] = prev[0]
        if prev[1]:
            det['folded_sheet'] = prev[1]
        if prev[2] != '':
            info['n_folded_flat'] = prev[2]
    elif man is not None and cloth:
        usda = bundle / man.get('stage', 'scene.usda')
        if usda.exists():
            try:
                fs = fold_scan(usda)
                bad = [(k, v[0]) for k, v in fs.items() if v[0] is not None and v[0] > 90 and not v[1]]
                unk = [k for k, v in fs.items() if v[0] is None]
                if bad:
                    res['folded_sheet'] = 1
                    det['folded_sheet'] = f'{len(bad)} sheets crease>90deg w/ flat rest bend: ' + \
                        ', '.join(f'{k}({d:.0f})' for k, d in bad[:4])
                elif unk and not fs:
                    res['folded_sheet'] = 'unknown'
                info['n_folded_flat'] = len(bad)
                if not fs:
                    res['folded_sheet'] = 'unknown'; det['folded_sheet'] = 'no surface-deformable mesh parsed'
            except Exception as e:
                res['folded_sheet'] = 'unknown'; det['folded_sheet'] = f'parse error {type(e).__name__}'
        else:
            res['folded_sheet'] = 'unknown'; det['folded_sheet'] = 'no stage file'

    # 3. static_mech
    if man is None:
        res['static_mech'] = 'unknown'
    else:
        sm = []
        for m in man.get('mechanisms') or []:
            if m.get('type') not in ('snap', 'join', 'screw'):
                continue
            parent = (m.get('bodies') or [''])[0]
            is_body = parent in body_poses or any(k.startswith(parent + '/') for k in body_poses)
            if parent == '/root' or (parent and not is_body):
                rp = ((m.get('params') or {}).get('rel_pose') or {}).get('p')
                sus = ''
                if parent == '/root' and rp and abs(rp[2]) < 0.05 and max(abs(x) for x in rp) < 0.5:
                    sus = ' SUSPECT: world-frame rel_pose near origin (un-composed, in floor)'
                    info['static_mech_suspect'] = 1
                sm.append(f"{m['name']}[{m['type']}] parent={parent} rel_p={[round(x, 3) for x in rp] if rp else None}{sus}")
        if sm:
            res['static_mech'] = 1
            det['static_mech'] = '; '.join(sm[:3])

    # 4. aabb_concave
    ac = []
    for n, r in by_name.items():
        col = r['kw'].get('collider')
        if not isinstance(col, str) or col.lower() not in ('aabb', 'box', 'boundingcube', 'bbox', 'cube'):
            continue
        asset = r['kw'].get('asset')
        ratio = obj_volume_ratio(asset) if isinstance(asset, str) and asset.lower().endswith('.obj') else None
        why = []
        if CONTAINERISH.search(n) or (isinstance(asset, str) and CONTAINERISH.search(Path(asset).stem)):
            why.append('container-like name')
        if ratio is not None and ratio < 0.75:
            why.append(f'solidity={ratio:.2f}')
        if why:
            ac.append(f"{n}({col},{'static' if r['kw'].get('static') else 'dyn'}: {','.join(why)})")
    # regex fallback when the stub failed
    if not recs:
        for m in re.finditer(r"name\s*=\s*f?['\"]([^'\"]+)['\"][^)]*?collider\s*=\s*['\"](aabb|box|boundingCube)['\"]", src, re.S):
            if CONTAINERISH.search(m.group(1)):
                ac.append(f'{m.group(1)}({m.group(2)}, regex)')
    if ac:
        task_objs = {v for c in checks for k in ('a', 'b') for v in [(c.get('args') or {}).get(k)] if isinstance(v, str)}
        res['aabb_concave'] = 1
        ac.sort(key=lambda s: 0 if s.split('(')[0] in task_objs else 1)
        det['aabb_concave'] = f'{len(ac)} parts: ' + '; '.join(ac[:3])
        info['aabb_task_part'] = int(any(s.split('(')[0] in task_objs for s in ac))

    # helpers for geometry
    def half_h(n):
        """origin height above the object's bottom (None = deformable/unknown)."""
        r = by_name.get(n)
        if r is None or n in soft:
            return None
        kw = r['kw']; c = r['ctor']
        if c in ('box', 'slab'):
            h = vec(kw.get('half')); return h[2] if h else None
        if c == 'cylinder':
            for k in ('half_height', 'half_len', 'half_length'):
                if fnum(kw.get(k)) is not None: return fnum(kw[k])
            if fnum(kw.get('height')) is not None: return fnum(kw['height']) / 2
            if fnum(kw.get('length')) is not None: return fnum(kw['length']) / 2
            return None
        if c == 'sphere':
            return fnum(kw.get('radius'))
        if c in ('body', 'articulated', 'AssetSpec'):
            return 0.0
        return None

    def height_of(n):
        r = by_name.get(n)
        if r is None:
            return None
        kw = r['kw']
        if r['ctor'] in ('box', 'slab', 'StaticSpec'):
            h = vec(kw.get('half')); return 2 * h[2] if h else None
        if r['ctor'] == 'cylinder':
            hh = half_h(n); return 2 * hh if hh is not None else None
        return None

    def footprint(n):
        """(xmin, ymin, xmax, ymax, zc) in the work-surface frame from scene.py (manifest pose if dynamic)."""
        r = by_name.get(n)
        if r is None:
            return None
        kw = r['kw']; at = vec(kw.get('at'))
        if at is None:
            return None
        c = r['ctor']
        if c in ('box', 'slab', 'StaticSpec'):
            h = vec(kw.get('half'))
            if h:
                return (at[0] - h[0], at[1] - h[1], at[0] + h[0], at[1] + h[1], at[2])
        if c in ('paper', 'sheet', 'cloth', 'towel'):
            sz = vec(kw.get('size'), 2)
            if sz:
                return (at[0], at[1], at[0] + sz[0], at[1] + sz[1], at[2])
        if c == 'cylinder' and fnum(kw.get('radius')):
            rr = fnum(kw['radius']); return (at[0] - rr, at[1] - rr, at[0] + rr, at[1] + rr, at[2])
        return (at[0] - 0.005, at[1] - 0.005, at[0] + 0.005, at[1] + 0.005, at[2])

    def support_top(x, y, zmax):
        best = None
        for n, r in by_name.items():
            if r['ctor'] not in SUPPORT_CTORS and not r['kw'].get('static'):
                continue
            fp = footprint(n); h = height_of(n)
            if fp is None or h is None:
                continue
            top = fp[4] + h / 2
            if fp[0] <= x <= fp[2] and fp[1] <= y <= fp[3] and top <= zmax + 1e-4:
                best = top if best is None else max(best, top)
        return best

    def region_box(rname):
        r = regions.get(rname) or {}
        xy, z = r.get('xy_ranges'), r.get('z_range', [0.0, 0.15])
        if not (isinstance(xy, list) and len(xy) == 4 and all(fnum(v) is not None for v in xy)):
            return None
        if not (isinstance(z, list) and len(z) == 2 and all(fnum(v) is not None for v in z)):
            z = [0.0, 0.15]
        return [min(xy[0], xy[2]), min(xy[1], xy[3]), max(xy[0], xy[2]), max(xy[1], xy[3]), z[0], z[1], r.get('frame', '')]

    contain = [c for c in checks if c.get('measure') == 'containment']
    dest = {}  # region -> set of a's (destination: op >= / >)
    for c in contain:
        a, b = (c.get('args') or {}).get('a'), (c.get('args') or {}).get('b')
        if isinstance(b, str) and b in regions and str(c.get('op', '')).startswith('>'):
            if isinstance(a, str):
                dest.setdefault(b, set()).add(a)

    # 5. cavity_in_notes
    cv = []
    bounds_in_notes = bool(re.search(r'cavity|interior|region|bounds|floor polygon|tray|inner|footprint|between', notes, re.I)) \
        and len(re.findall(r'-?\d*\.\d+', notes)) >= 2
    for c in contain:
        args = c.get('args') or {}
        b = args.get('b')
        if not isinstance(b, str) or b in regions or args.get('region') is not None:
            continue
        if b in cavities:
            continue
        h = height_of(b)
        thin = h is not None and h < THIN_M
        if bounds_in_notes or thin:
            cv.append(f"containment({args.get('a')},{b}): no RegionSpec/cavity" +
                      (' + notes give bounds' if bounds_in_notes else '') + (f' + thin({h * 100:.1f}cm)' if thin else ''))
    if cv:
        res['cavity_in_notes'] = 1
        det['cavity_in_notes'] = f'{len(cv)} checks: ' + '; '.join(sorted(set(cv))[:2])

    # 6. zero_margin_region
    zm = []
    for c in contain:
        args = c.get('args') or {}
        a, b = args.get('a'), args.get('b')
        if not (isinstance(b, str) and b in regions and isinstance(a, str)) or not str(c.get('op', '')).startswith('>'):
            continue
        rb = region_box(b)
        ha = half_h(a)
        if rb is None or ha is None:
            continue
        zlo, frame = rb[4], rb[6]
        if not frame:
            cx, cy = (rb[0] + rb[2]) / 2, (rb[1] + rb[3]) / 2
            top = support_top(cx, cy, rb[5])
            if top is None:
                continue
            margin = top + ha - zlo
            if margin < 0.001:
                zm.append(f'{a} in {b}: rest origin z={top + ha:.4f} vs z_lo={zlo:.4f} (margin {margin * 1000:+.1f} mm)')
        elif ha == 0.0 and -0.0005 <= zlo <= 0.006:
            zm.append(f'{a}(base origin) in {b}@{frame}: z_lo={zlo:.4f} at container floor level')
    if zm:
        res['zero_margin_region'] = 1
        det['zero_margin_region'] = '; '.join(sorted(set(zm))[:2])

    # 7. region_overlap
    ro = []
    all_a = {v for c in checks for v in [(c.get('args') or {}).get('a')] if isinstance(v, str)}
    for rname, a_set in dest.items():
        rb = region_box(rname)
        if rb is None:
            continue
        frame = rb[6]
        off = [0.0, 0.0, 0.0]
        if frame:
            fr = by_name.get(frame)
            at = vec(fr['kw'].get('at')) if fr else None
            if at is None or (fr and not fr['kw'].get('static') and fr['ctor'] not in ('slab', 'StaticSpec')):
                continue  # moving frame: start overlap not meaningful
            off = at
        x0, y0, x1, y1 = rb[0] + off[0], rb[1] + off[1], rb[2] + off[0], rb[3] + off[1]
        z0, z1 = rb[4] + off[2], rb[5] + off[2]
        for n, r in by_name.items():
            if n in a_set or n == frame or r['ctor'] in ('RegionSpec', 'robot', 'Scene', 'CellSpec', 'register_cell'):
                continue
            if r['ctor'] in ('slab', 'StaticSpec', 'post') or r['kw'].get('static'):
                continue  # fixtures (container walls, tables) are not 'objects at their start pose'
            fp = footprint(n)
            if fp is None:
                continue
            hgt = height_of(n)
            if hgt is not None:  # box/slab/cylinder: at = centre
                bot, top = fp[4] - hgt / 2, fp[4] + hgt / 2
            else:  # asset / deformable: at ~ its base
                bot, top = fp[4], fp[4] + 0.005
            if top <= z0 + 0.003 or bot >= z1:
                continue  # a support under the region, or above it
            ix = max(0.0, min(x1, fp[2]) - max(x0, fp[0])); iy = max(0.0, min(y1, fp[3]) - max(y0, fp[1]))
            area = ix * iy
            amin = min((x1 - x0) * (y1 - y0), max((fp[2] - fp[0]) * (fp[3] - fp[1]), 1e-4))
            if area > 0.1 * amin:
                ro.append(f"{rname} overlaps {n}{' (task obj)' if n in all_a else ''} start ({area / amin:.0%})")
    if ro:
        res['region_overlap'] = 1
        det['region_overlap'] = '; '.join(ro[:3])

    # 8. held_goal
    hg = []
    contained = {v for c in contain if str(c.get('op', '')).startswith('>') for v in [(c.get('args') or {}).get('a')] if isinstance(v, str)}
    txt = (final_txt + ' ' + notes).lower()
    for c in checks:
        args = c.get('args') or {}
        a = args.get('a')
        if c.get('measure') != 'height' or not str(c.get('op', '')).startswith('>') or c.get('holds_at_start'):
            continue
        if not isinstance(a, str) or a in contained:
            continue
        toks = [t for t in re.split(r'[_\d]+', a.lower()) if len(t) > 2]
        sents = [s for s in re.split(r'[.;]', txt) if any(t in s for t in toks)]
        kw = [s for s in sents if re.search(r'\b(lift(ed)?|held|holds?|holding|in the air|raised|hover|in hand|mid-air|aloft)\b', s)]
        if kw:
            hg.append(f"height({a}{','+args['b'] if args.get('b') else ''}){c.get('op')}{c.get('value')}: '{kw[0].strip()[:80]}'")
        elif not args.get('b'):
            info.setdefault('held_weak', []).append(f'height({a})>{c.get("value")}')
    if hg:
        res['held_goal'] = 1
        det['held_goal'] = '; '.join(hg[:2])

    # 9. device_logic
    dl = []
    if man is None:
        res['device_logic'] = 'unknown'
    else:
        for r in recs:
            if r['ctor'] in MECH_CTORS:
                n = rec_name(r)
                if n and n not in mech_names:
                    dl.append(f'rss.{r["ctor"]}({n}) not exported')
        for a in stub.get('adds') or []:
            if a.get('module') not in ('robosimstudio',) and DEVICE_CLS.search(a.get('cls', '')):
                nm = (a.get('fields') or {}).get('name')
                if not (isinstance(nm, str) and nm in mech_names):
                    dl.append(f"custom {a['cls']}({nm}) not exported")
        extra_py = [e for e in os.listdir(twin) if e.endswith('.py') and e not in ('scene.py', 'stock_geometry.py')]
        weak = []
        for e in extra_py:
            try:
                t = (twin / e).read_text(errors='ignore')
            except Exception:
                continue
            if re.search(r'after_step|observer|on_step|device_reading', t):
                weak.append(f'{e}: python step/observer logic')
        if weak:
            info['device_py_weak'] = '; '.join(weak[:3])
            if dl:
                dl += weak
        if dl:
            res['device_logic'] = 1
            det['device_logic'] = '; '.join(dl[:3])

    # 10. missing_mech_names
    if man is None:
        res['missing_mech_names'] = 'unknown'
    else:
        miss = sorted({str((c.get('args') or {}).get('a')) for c in checks if c.get('measure') == 'mechanism_state'
                       and str((c.get('args') or {}).get('a')) not in mech_names}, key=str)
        if miss:
            res['missing_mech_names'] = 1
            det['missing_mech_names'] = f'not in manifest mechanisms: {miss[:5]}'
    return res, det, info


def scan_eval(row, sdir, entries):
    res = {f: 'unknown' for f in FLAGS}
    det = {'all': 'eval-native format (task_definition.json): only film flags computed'}
    info = {'format': 'eval'}
    td = json.loads((sdir / 'task_definition.json').read_text())
    binds = td.get('native_object_bindings') or {}
    surf = {n for n, v in binds.items() if (v.get('deformable') or {}).get('kind') in ('surface', 'cloth', 'shell')
            or 'Surface' in str((v.get('deformable') or {}).get('sim_schema', ''))}
    vol = {n for n, v in binds.items() if v.get('deformable')}
    res['film_bag'] = 1 if surf else 0
    if surf:
        det['film_bag'] = f'{len(surf)} surface deformables: {",".join(sorted(surf)[:4])}'
    preds = ((td.get('success_conditions') or {}).get('all_scene_predicates')) or []
    hits = [f"{p['predicate']}({p['args'][0]},{p['args'][1]})" for p in preds if len(p.get('args') or []) >= 2
            and p['args'][1] in surf and p['args'][0] not in vol]
    res['film_into'] = 1 if hits else 0
    if hits:
        det['film_into'] = '; '.join(hits[:3])
    info['n_surface_deformables'] = len(surf)
    return res, det, info


def scan_one(row):
    t0 = time.time()
    out = {'scene_id': row['scene_id'], 'cohort': row['frozen_cohort'], 'path': row['path'], 'status': 'ok'}
    try:
        if row['fix'].startswith('NEEDS FIX') and row['exists'] != 'True':
            out['status'] = 'missing'
            return out, {}, {}
        sdir = Path(row['path'])
        try:
            entries = os.listdir(sdir)
        except FileNotFoundError:
            out['status'] = 'missing'
            return out, {}, {}
        if 'twin' in entries:
            res, det, info = scan_rss(row, sdir, entries)
            info['format'] = 'rss'
        elif 'task_definition.json' in entries:
            res, det, info = scan_eval(row, sdir, entries)
        else:
            out['status'] = 'unknown_layout'
            return out, {}, {}
        out.update(res)
        info['secs'] = round(time.time() - t0, 1)
        return out, det, info
    except Exception as e:
        out['status'] = f'error: {type(e).__name__}: {str(e)[:150]}'
        return out, {'trace': traceback.format_exc()[-400:]}, {}


def main():
    args = sys.argv[1:]
    only = None; workers = 8; outp = Path.home() / 'Desktop' / 'frozen1000_static_scan.csv'
    if '--only' in args:
        only = args[args.index('--only') + 1].split(',')
        outp = HERE / 'test_scan.csv'
    rows = list(csv.DictReader(open(CSV_IN)))
    if only:
        rows = [r for r in rows if any(o in r['scene_id'] for o in only)]
    WORK.mkdir(exist_ok=True); CACHE.mkdir(exist_ok=True)
    results = []
    with Pool(workers) as p:
        for i, (out, det, info) in enumerate(p.imap_unordered(scan_one, rows, chunksize=1)):
            results.append((out, det, info))
            if i % 50 == 0:
                print(f'{i + 1}/{len(rows)} {out["scene_id"]} {out["status"]}', flush=True)
    results.sort(key=lambda x: x[0]['scene_id'])
    cols = ['scene_id', 'cohort', 'status', 'format'] + FLAGS + ['n_surface_deformables', 'n_baglike', 'n_folded_flat',
                                                                 'static_mech_suspect', 'device_py_weak', 'aabb_task_part',
                                                                 'stub_error', 'detail', 'path']
    with open(outp, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        for out, det, info in results:
            d = dict(out)
            d['format'] = info.get('format', '')
            for k in ('n_surface_deformables', 'n_baglike', 'n_folded_flat', 'stub_error', 'static_mech_suspect',
                      'device_py_weak', 'aabb_task_part'):
                d[k] = info.get(k, '')
            if out['status'] != 'ok':
                for fl in FLAGS:
                    d.setdefault(fl, 'missing' if out['status'] == 'missing' else 'unknown')
            d['detail'] = ' | '.join(f'{k}: {v}' for k, v in det.items())
            w.writerow(d)
    (HERE / ('results_full.json' if not only else 'results_test.json')).write_text(json.dumps(results, default=str))
    print('wrote', outp)


if __name__ == '__main__':
    main()
