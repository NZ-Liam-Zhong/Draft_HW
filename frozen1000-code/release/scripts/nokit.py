"""nokit.check(S, sid, ov, fmd5): coordinator 2026-11-20 - a film out/ bundle WITHOUT a VERIFY 'kit' block ships through the pair route only if
S/nokit_allow.txt has a line '<sid> <scene.usda md5 or prefix>  # reason'. Returns a refusal message or None."""
import os
def check(S, sid, ov, fmd5):
    if isinstance(ov.get('kit'), dict): return None
    p = f'{S}/nokit_allow.txt'
    for l in (open(p).read().splitlines() if os.path.exists(p) else []):
        f = l.split('#', 1)[0].split()
        if len(f) >= 2 and f[0] == sid and len(f[1]) >= 8 and fmd5.startswith(f[1]): return None
    return f'bundle {fmd5[:8]} has no kit block and is not in nokit_allow.txt (needs a coordinator per-sid+md5 entry)'
