#!/usr/bin/env python3
"""fixer_yield.py: exit 0 (= film worker must yield, start nothing) on the fixer VM (l4h) when fixer work holds or wants
Isaac: an Isaac slot lock (/tmp/isaac_slot_*) held by a process that is not under the film fleet (the fixers' dq level1,
r3_verify, mpm_cmp, ...), or a fixer pipeline process running (~/rss/fixes*, fx.sh, stg.sh, r3_verify, mpm_cmp).
Exit 1 = free. Errors count as "yield". The 2 always-free slots are kept by fr_fleet.sh's reserved-slot argument."""
import os, subprocess, sys
FIXER = ("/rss/fixes", "fx.sh", "stg.sh", "r3_verify", "mpm_cmp")
def chain(p):
    cmds = []
    for _ in range(40):
        try:
            cmds.append(open(f"/proc/{p}/cmdline", "rb").read().replace(b"\0", b" ").decode(errors="replace"))
            p = open(f"/proc/{p}/stat").read().rsplit(")", 1)[1].split()[1]
        except Exception:
            break
        if p in ("0", "1"): break
    return cmds
def is_film(cmds): return any("fr_fleet" in c or "fr_scene.sh" in c or "rep_eval.sh" in c or "film_reexport/tools" in c for c in cmds)
def why():
    me = str(os.getpid())
    try:
        held = subprocess.run("lsof -t /tmp/isaac_slot_* 2>/dev/null", shell=True, capture_output=True, text=True).stdout.split()
    except Exception as e:
        return f"lsof failed ({e})"
    for p in set(held):
        c = chain(p)
        if c and not is_film(c):
            return f"Isaac slot held by non-film pid {p}: {c[0][:80]}"
    for p in os.listdir("/proc"):
        if not p.isdigit() or p == me: continue
        try: cmd = open(f"/proc/{p}/cmdline", "rb").read().replace(b"\0", b" ").decode(errors="replace")
        except Exception: continue
        if any(f in cmd for f in FIXER) and "fixer_yield" not in cmd and not is_film(chain(p)):
            return f"fixer process {p}: {cmd[:80]}"
    return None
w = why()
if "-v" in sys.argv: print("YIELD: " + w if w else "free")
sys.exit(0 if w else 1)
