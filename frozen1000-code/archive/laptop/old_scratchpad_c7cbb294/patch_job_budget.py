"""Total time budget per scene (user-approved 2026-11-06): no scene may hold a worker for hours across repair and fresh
rebuilds (043d8f03 ran 6.1 h). Before another attempt, stop if the time spent plus that attempt's limit would pass
RSS_JOB_BUDGET_SECONDS (default 9000 = 2.5 h); the best attempt is kept, and a failed scene still goes to C's repair lane."""
import sys, shutil
p = sys.argv[1]; t = open(p).read(); shutil.copy(p, p + ".bak_budget")
a = 'MAX_RETRIES = 2  # after the first build: e.g. a repair, then a fresh build\n'
assert t.count(a) == 1
t = t.replace(a, a + 'JOB_BUDGET_SECONDS = int(os.environ.get("RSS_JOB_BUDGET_SECONDS", "9000"))  # whole scene, all attempts (2026-11-06)\n')
b = '''    records = [first]
    save_attempt(name, start_k, result)
'''
assert t.count(b) == 1
t = t.replace(b, b + '''    try:
        t0 = datetime.datetime.strptime(status.get("started_at", ""), "%Y-%m-%dT%H:%M:%S%z").timestamp()
    except ValueError:
        t0 = time.time()
''')
c = '''        mode = next_mode(prev["verdict"], prev["mode"])
        before = None
'''
assert t.count(c) == 1
t = t.replace(c, '''        mode = next_mode(prev["verdict"], prev["mode"])
        spent = time.time() - t0
        nxt = REPAIR_SECONDS if mode == "repair" else AGENT_SECONDS
        if spent + nxt > JOB_BUDGET_SECONDS:
            status["budget_stopped"] = {"spent_s": round(spent), "next": mode, "budget_s": JOB_BUDGET_SECONDS}
            log(f"{name}: time budget: {spent / 60:.0f} min spent, a {mode} ({nxt // 60} min) would pass "
                f"{JOB_BUDGET_SECONDS // 60} min; keeping the best attempt")
            break
        before = None
''')
if "\nimport datetime" not in t and "import datetime" not in t.split("\n\n")[0]:
    t = t.replace("\nimport ", "\nimport datetime\nimport ", 1)
open(p, "w").write(t)
print("patched")
