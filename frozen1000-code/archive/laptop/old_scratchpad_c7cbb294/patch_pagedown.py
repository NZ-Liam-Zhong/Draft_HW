"""patch_pagedown.py <runner.py> <prompt.md> (user-approved 2026-11-09): a crashed page may be restarted by the agent on
its own port (the runner writes .page_port), and a page found dead after the session is recorded (page_was_down)."""
import sys, shutil
rp, pp = sys.argv[1], sys.argv[2]
s = open(rp).read()
old1 = '''    rec["up_seconds"] = round(time.time() - t0, 1)
    if "error" in rec["up"] and "already" not in str(rec["up"].get("error")):
        rec["outcome"] = "page did not come up"
        return rec
'''
new1 = old1 + '''    try:  # 2026-11-09: the agent restarts a crashed page on this port (prompt.md, step 1)
        (twin / ".page_port").write_text(str(port))
    except OSError:
        pass
'''
old2 = '''        if "no server" in err or "the server at" in err:
            ctl_json(twin, ["up", "--port", str(port), "--timeout", "600"], env, timeout=700)'''
new2 = '''        if "no server" in err or "the server at" in err:
            res_down = True  # 2026-11-09: the page had died during the session (recorded as page_was_down)
            ctl_json(twin, ["up", "--port", str(port), "--timeout", "600"], env, timeout=700)'''
old3 = '''    res = {}
    for _ in range(3):
        res = ctl_json(twin, ["check", "--steps", str(CHECK_STEPS)], env, timeout=900)
        err = str(res.get("error") or "")
        if not err:
            return res'''
new3 = '''    res = {}
    res_down = False
    for _ in range(3):
        res = ctl_json(twin, ["check", "--steps", str(CHECK_STEPS)], env, timeout=900)
        err = str(res.get("error") or "")
        if not err:
            if res_down and isinstance(res, dict):
                res["page_was_down"] = True
            return res'''
for o in (old1, old2, old3):
    assert s.count(o) == 1, o[:60]
s = s.replace(old1, new1).replace(old2, new2).replace(old3, new3)
s = s.replace('''            ctl_json(twin, ["status", "--wait"], env, timeout=900)
    return res
''', '''            ctl_json(twin, ["status", "--wait"], env, timeout=900)
    if res_down and isinstance(res, dict):
        res["page_was_down"] = True
    return res
''', 1)
shutil.copy(rp, rp + ".bak_pagedown1109"); open(rp, "w").write(s)
p = open(pp).read()
oldp = '''1. The page is already up for this folder. Start with `./ctl status --wait`. Never run `./ctl up`, `./ctl quit`
   or `./ctl new`, and never restart the page.'''
newp = '''1. The page is already up for this folder. Start with `./ctl status --wait`. Never run `./ctl quit` or `./ctl new`,
   and never restart a page that is up (busy rebuilding or rendering is up: wait with `./ctl status --wait`). Only if
   the page has CRASHED (`./ctl status` says there is no server, or a command fails because the server is gone),
   bring it back on its own port: `./ctl up --port $(cat .page_port) --timeout 600`, then `./ctl status --wait`, and
   carry on with the live checks and comparisons; at most twice per session. If it crashed because of something in
   scene.py (a native crash while building), fix that first. Say in REPORT.md under "## Page restarts" when and why.'''
assert p.count(oldp) == 1
shutil.copy(pp, pp + ".bak_pagedown1109"); open(pp, "w").write(p.replace(oldp, newp))
print("patched")
