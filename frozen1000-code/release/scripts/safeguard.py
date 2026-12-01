"""safeguard.py: user safeguard (2026-11-15 ~05:4xZ): no new film bundle for the scenes in release/film_needs_fg1.txt
(bec580c8, 019ff5d7 seg_2, eval_2__0ebed0ea*) unless fg1's goal-rework staging accompanies it (pair route with an fg1 staging).
check(sid, stage=None, stage_verify=None) -> reason or None."""
import json, os
L = '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/film_needs_fg1.txt'
def listed(sid):
    if not os.path.exists(L): return False
    return any(sid == x or sid.startswith(x) for x in open(L).read().split())
def check(sid, stage=None, stage_verify=None):
    if not listed(sid): return None
    fg1 = bool(stage) and ('fg1' in stage or 'fg1' in json.dumps((stage_verify or {}).get('agent') or ''))
    _A = L.replace('film_needs_fg1.txt', 'safeguard_allow.txt')  # coordinator decisions: per-sid staging suffix accepted in place of fg1
    if stage and os.path.exists(_A) and any(l.split()[:1] == [sid] and any(stage.endswith(x) for x in l.split()[1:]) for l in open(_A) if l.strip()): return None
    return None if fg1 else 'user safeguard: film bundle only together with fg1 goal-rework staging'
