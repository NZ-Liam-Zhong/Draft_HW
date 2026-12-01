"""DRAFT for the user's review (2026-11-06, not deployed): stop wasting D workers on clips whose images Azure's
content filter blocks. Today 3 clips each burned about 2.5 worker-hours (3 agent restarts per attempt x build + 2
fresh). With this, the first blocked session ends the clip: no restart, no repair/fresh; status records it.
Apply: python3 patch_content_block.py <runner.py>; takes effect at D's next drain-restart."""
import sys
p = sys.argv[1]; t = open(p).read()
a = '''        if r["timed_out"] or r["exit"] == 0 or delivered or deadline - time.time() < 300:
            break'''
assert a in t
t = t.replace(a, a + '''
        try:  # Azure refuses this clip's images: restarting cannot help (2026-11-06)
            if "content policy violation" in (logs / "agent.jsonl").read_text(errors="replace")[-20000:]:
                r["content_blocked"] = True
                log(f"{name}: Azure's content filter blocks this clip's images; not restarting")
                break
        except OSError:
            pass''')
b = '''    while (records[-1].get("verdict") or {}).get("class") in ("local", "scene_wide") and len(records) <= MAX_RETRIES:
        prev = records[-1]'''
assert b in t
t = t.replace(b, b + '''
        if "content policy violation" in ((logs / "agent.jsonl").read_text(errors="replace")[-20000:]
                                          if (logs / "agent.jsonl").exists() else ""):
            status["content_blocked"] = True
            log(f"{name}: content-filter blocked: no repair or rebuild")
            break''')
open(p, "w").write(t); print("patched")
