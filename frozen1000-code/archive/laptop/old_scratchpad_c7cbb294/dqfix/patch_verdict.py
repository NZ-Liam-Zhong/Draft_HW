"""patch_verdict.py <dq.py>: a Level 1 GOAL VALID verdict line must agree with the measured level1_result
(pass True, stable, finite); otherwise dq.py writes the measured verdict and keeps the agent's line beside it."""
import os, sys
p = sys.argv[1]
s = open(p).read()
if "_measured_level1_verdict" in s:
    print("already patched"); sys.exit(0)
anchor = '''    res["verdict_line"] = d.read_text().splitlines()[0][:200] if d.exists() else "(no DOABILITY.md)"\n'''
assert anchor in s, "anchor not found"
add = anchor + '''    _mv = _measured_level1_verdict(twin, d, res["verdict_line"])
    if _mv:
        res["agent_verdict_line"] = res["verdict_line"]
        res["verdict_line"] = _mv
'''
helper = '''

def _measured_level1_verdict(twin, d, line):
    """A Level 1 'GOAL VALID' line the measurement does not support: the measured verdict to use instead, else None.
    The label comes from doability/level1/level1_result.json (pass, stable, finite) so it cannot disagree with it."""
    try:
        if not str(line).startswith("GOAL VALID") or not str(d.name).startswith("DOABILITY_L1"):
            return None
        lr = twin / "doability" / "level1" / "level1_result.json"
        if not lr.exists():
            return "GOAL NOT MEASURED: no doability/level1/level1_result.json (agent wrote GOAL VALID)"
        r = json.loads(lr.read_text())
        if r.get("pass") is True and r.get("stable") is not False and r.get("finite") is not False:
            return None
        return (f"GOAL INVALID (measured: pass={r.get('pass')}, checks_pass={r.get('checks_pass')}, "
                f"stable={r.get('stable')}, finite={r.get('finite')}; agent wrote GOAL VALID)")
    except Exception as exc:  # noqa: BLE001
        return f"GOAL NOT MEASURED: level1_result unreadable ({type(exc).__name__})"
'''
s = s.replace(anchor, add, 1)
s = s.replace("\ndef main():", helper + "\n\ndef main():", 1)
tmp = p + ".tmp"
open(tmp, "w").write(s)
os.replace(tmp, p)
print("patched")
