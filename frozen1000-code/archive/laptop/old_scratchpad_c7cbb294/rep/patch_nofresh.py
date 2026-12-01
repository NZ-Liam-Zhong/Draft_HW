import sys
p = sys.argv[1]; t = open(p).read()
old = '''        mode = next_mode(prev["verdict"], prev["mode"])
        before = None'''
assert old in t
new = '''        mode = next_mode(prev["verdict"], prev["mode"])
        if mode == "fresh" and os.environ.get("RSS_NO_FRESH") == "1":
            # C's repair lane (2026-11-06): no scene is created here; one that needs a fresh build goes back to D
            log(f"{name}: needs a fresh build: left for D ({prev['verdict']['class']}: {prev['verdict']['why']})")
            status["needs_fresh_on_d"] = True
            break
        before = None'''
open(p, "w").write(t.replace(old, new)); print("patched")
