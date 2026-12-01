"""kitcut.check(kit_md5, accepted_text, verify): coordinator 2026-11-20 - kit a0ce0497 publishes are accepted only if ACCEPTED before W4 (2026-11-20T11:40Z); later ones lack the settle guard."""
import re
CUT = '2026-11-20T11:40'
def check(kit_md5, accepted_text, verify=None):
    if not str(kit_md5 or '').startswith('a0ce0497'): return None
    m = re.search(r'\d{4}-\d\d-\d\dT\d\d:\d\d(:\d\d)?', accepted_text or '')
    ts = m.group(0) if m else str((verify or {}).get('published_to_out_utc') or '')
    if not ts: return 'kit a0ce0497: no ACCEPTED timestamp, cannot prove pre-W4 publish'
    return None if ts[:16] < CUT else f'kit a0ce0497 publish accepted {ts[:16]}Z after W4 cutoff {CUT}Z (no settle guard): needs e2a158e8 re-publish'
