"""pipecheck.py: film pipe pairing rule (coordinator 2026-11-16): for a shared usd_export listed in release/film_pipe_pairs.txt,
the bundle's patched (film) pipe md5 must be the listed one; otherwise hold (e.g. soft_contact patch on an older base)."""
import json, re
P = '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/film_pipe_pairs.txt'
def check(export_settings):
    s = json.dumps(export_settings or {})
    d = dict(re.findall(r'"(shared_usd_export_md5|patched_usd_export_md5)": "(\w{8})', s))
    pairs = dict(l.split()[:2] for l in open(P) if l.strip())
    sh, pa = d.get('shared_usd_export_md5'), d.get('patched_usd_export_md5')
    if sh in pairs and pa != pairs[sh]: return f'film pipe pairing: shared {sh} needs patched {pairs[sh]}, bundle has {pa}'
    return None
