"""delta.py: DELTA RELEASE helper (user-approved 2026-11-15).
Apply an overlay {rel: src_path} onto a live Usable scene folder, copying only files whose content differs.
Files that are replaced or removed are moved into a delta backup folder (same relative paths) next to the scene
(<scene><tag>, picked up by move_backups.py like any other backup). DELTA_BACKUP.json in that folder records the plan
with old/new sha256 so rollback.py can restore exactly. Callers keep all their gates; this only does the write."""
import datetime, hashlib, json, os, shutil

MANIFEST = 'DELTA_BACKUP.json'
TMPX = '.dnew_tmp'


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
def _copy(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)  # plain copy (copy_file_range can come up short on CIFS)
    if os.path.getsize(dst) != os.path.getsize(src): raise IOError('size mismatch ' + dst)
    shutil.copystat(src, dst)


def walk_rel(root, sub):
    out = []
    base = os.path.join(root, sub)
    for dp, dn, fn in os.walk(base):
        for f in fn: out.append(os.path.relpath(os.path.join(dp, f), root))
    return out


def plan(d, overlay, remove_under=()):
    """overlay: {rel: src}. remove_under: dirs (e.g. 'isaac') whose live files not in overlay are removed (bundle replaced)."""
    replaced, added, same, oldsha, newsha = [], [], [], {}, {}
    for rel, src in sorted(overlay.items()):
        newsha[rel] = sha(src)
        p = os.path.join(d, rel)
        if os.path.isfile(p):
            oldsha[rel] = sha(p)
            (same if oldsha[rel] == newsha[rel] else replaced).append(rel)
        else:
            added.append(rel)
    removed = []
    for sub in remove_under:
        for rel in walk_rel(d, sub):
            if rel not in overlay and not rel.endswith(TMPX):
                removed.append(rel); oldsha[rel] = sha(os.path.join(d, rel))
    return {'replaced': replaced, 'added': added, 'removed': sorted(removed), 'unchanged': len(same),
            'old_sha256': {k: oldsha[k] for k in replaced + removed}, 'new_sha256': {k: newsha[k] for k in replaced + added}}


def apply(d, overlay, bak, pl, kind, die):
    """Stage new files beside the live ones, verify, then swap file by file; old versions are moved into bak."""
    if os.path.exists(bak): die('backup exists ' + bak)
    os.makedirs(bak)
    man = dict(pl, kind='delta', release=kind, scene=d, created=datetime.datetime.now().astimezone().isoformat(timespec='seconds'), status='staging')
    def wman():
        with open(os.path.join(bak, MANIFEST + '.tmp'), 'w') as f: json.dump(man, f, indent=1)
        os.replace(os.path.join(bak, MANIFEST + '.tmp'), os.path.join(bak, MANIFEST))
    wman()
    staged = []
    try:
        for rel in pl['replaced'] + pl['added']:
            t = os.path.join(d, rel) + TMPX; _copy(overlay[rel], t); staged.append(t)
            if sha(t) != pl['new_sha256'][rel]: raise IOError('NAS write mismatch ' + rel)
    except Exception as e:
        for t in staged:
            try: os.remove(t)  # own staging temp files only
            except OSError: pass
        man['status'] = 'aborted_before_swap (live scene unchanged)'; wman()
        die(f'delta staging failed: {e}')
    man['status'] = 'swapping'; wman()
    for rel in pl['replaced'] + pl['removed']:
        b = os.path.join(bak, rel); os.makedirs(os.path.dirname(b), exist_ok=True); os.rename(os.path.join(d, rel), b)
    for rel in pl['replaced'] + pl['added']:
        os.replace(os.path.join(d, rel) + TMPX, os.path.join(d, rel))
    for rel in pl['replaced'] + pl['added']:
        if sha(os.path.join(d, rel)) != pl['new_sha256'][rel]: man['status'] = 'complete_VERIFY_FAILED'; wman(); die('post-swap verify ' + rel)
    man['status'] = 'complete'; wman()
    return man


def summary(pl):
    return f"delta: {len(pl['replaced'])} replaced, {len(pl['added'])} added, {len(pl['removed'])} removed, {pl['unchanged']} unchanged"


def restore(cur, bak, park, die, dry=False):
    """Undo a delta release in place. Current files must still be the released versions."""
    man = json.load(open(os.path.join(bak, MANIFEST)))
    if man.get('status') != 'complete': die(f'delta backup status {man.get("status")!r}, restore by hand')
    for rel, h in man['new_sha256'].items():
        p = os.path.join(cur, rel)
        if not os.path.isfile(p) or sha(p) != h: die(f'{rel} changed since this release (later release? roll that back first)')
    for rel, h in man['old_sha256'].items():
        b = os.path.join(bak, rel)
        if not os.path.isfile(b) or sha(b) != h: die(f'backup copy of {rel} missing or altered')
    if dry: return man
    for rel in man['replaced'] + man['added']:
        q = os.path.join(park, rel); os.makedirs(os.path.dirname(q), exist_ok=True); os.rename(os.path.join(cur, rel), q)
    for rel in man['replaced'] + man['removed']:
        p = os.path.join(cur, rel); os.makedirs(os.path.dirname(p), exist_ok=True); os.rename(os.path.join(bak, rel), p)
    man['status'] = 'rolled_back'; man['parked'] = park
    with open(os.path.join(bak, MANIFEST + '.tmp'), 'w') as f: json.dump(man, f, indent=1)
    os.replace(os.path.join(bak, MANIFEST + '.tmp'), os.path.join(bak, MANIFEST))
    return man
