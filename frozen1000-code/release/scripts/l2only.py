"""l2only.py: L2-only scenes (coordinator standing rule 2026-11-15): every check moved unchanged to level2_checks_* by precedent,
so Level 1 has 0 checks by design and reports pass=false. Accept on '0 L1 checks + stable goal' evidence. Returns None if OK, else reason."""
import json
def check(verify, task, l1=None):
    if not str(verify.get('verdict') or '').upper().startswith('L2-ONLY'): return 'VERIFY verdict is not L2-ONLY'
    lv = verify.get('level1') if isinstance(verify.get('level1'), dict) else {}
    r = l1 if isinstance(l1, dict) else {}
    nchk = r.get('checks') if isinstance(r.get('checks'), list) else None
    if not (lv.get('checks') == '0/0' or nchk == []): return 'L1 is not 0 checks'
    if lv.get('stable') is not True or (r and r.get('stable') is not True): return 'goal not stable'
    if lv.get('failing') or lv.get('joint_breaks') or (r.get('joint_breaks') if r else None): return 'failing checks or joint breaks'
    if not str(lv.get('run_utc') or '') >= '2026-11-15T00:58': return 'L1 run_utc missing or before 00:58Z'
    s = task.get('success') if isinstance(task.get('success'), dict) else {}
    if s.get('checks'): return 'task still has Level 1 checks'
    if not any(k.startswith('level2_checks') and isinstance(v, list) and v for k, v in task.items()): return 'no level2_checks_* in task'
    return None
