#!/usr/bin/env python3
"""m34_yield.py: exit 0 (= film worker must yield, start nothing) when the m34 rebuild orchestrator on this VM has work
waiting or running: any scene whose stage is not final (queued / held / build / fix / l1 / mated / waiting), any orchestrator
session slot in use, a runner build in progress, or an Isaac slot lock held by a process that is not under the film fleet.
Exit 1 = l4k is free for film. Errors count as "yield" (orchestrator has priority)."""
import json, os, subprocess, sys, time
M = os.path.expanduser("~/rss/m34")
def why():
    try:
        hb = json.load(open(f"{M}/heartbeat.json"))
    except Exception as e:
        return f"no heartbeat ({e})"
    pid = hb.get("pid")
    if pid and os.path.exists(f"/proc/{pid}"):
        if time.time() - os.path.getmtime(f"{M}/heartbeat.json") > 1800:
            return "heartbeat older than 30 min (orchestrator busy or stalled)"
        busy = {k: v for k, v in (hb.get("slots") or {}).items() if v}
        if busy:
            return f"orchestrator slots in use: {busy}"
        pend = [s[13:21] + ":" + v.get("stage", "") for s, v in (hb.get("scenes") or {}).items()
                if not str(v.get("stage", "")).startswith("final") and v.get("stage") != "no source"]
        if pend:
            return f"orchestrator work waiting: {pend[:5]}"
    # Isaac slot locks held by anything that is not a descendant of the film fleet
    try:
        out = subprocess.run("lsof -t /tmp/isaac_slot_* 2>/dev/null", shell=True, capture_output=True, text=True).stdout.split()
    except Exception as e:
        return f"lsof failed ({e})"
    for p in set(out):
        q, film = p, False
        for _ in range(30):
            try:
                cmd = open(f"/proc/{q}/cmdline", "rb").read().replace(b"\0", b" ").decode(errors="replace")
                st = open(f"/proc/{q}/stat").read(); q = st.rsplit(")", 1)[1].split()[1]
            except Exception:
                break
            if "fr_fleet" in cmd or "fr_scene.sh" in cmd:
                film = True; break
            if q in ("0", "1"):
                break
        if not film:
            return f"Isaac slot held by non-film pid {p}"
    # runner build sessions (claude/codex agents working on a twin) -- the runner itself is a long-lived queue process
    r = subprocess.run("pgrep -f '[c]laude.*--print|[c]odex exec|[m]34_fix.py|[m]ated_check.py|[d]q.py level1'", shell=True, capture_output=True, text=True).stdout.split()
    r = [x for x in r if x != str(os.getpid())]
    if r:
        return f"m34 session processes running: {r[:4]}"
    return None
w = why()
if w:
    if "-v" in sys.argv: print("YIELD:", w)
    sys.exit(0)
if "-v" in sys.argv: print("free")
sys.exit(1)
