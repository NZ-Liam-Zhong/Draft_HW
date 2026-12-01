"""patch_tree_hash2.py <dq.py>: tree_hash also (1) skips generator-owned, time-stamped dirs/files (render_<ns>/...,
any path part ending in _<12+ digits>) and (2) normalises float noise / whitespace in text assets."""
import os, re, sys
p = sys.argv[1]
s = open(p).read()
if "_STAMPED_PART" in s:
    print("already patched"); sys.exit(0)
old = '''        files = [p] if p.is_file() else sorted(q for q in p.rglob("*") if q.is_file()) if p.exists() else []'''
assert old in s, "files line not found"
new = '''        files = [p] if p.is_file() else sorted(q for q in p.rglob("*") if q.is_file()) if p.exists() else []
        # generator-owned, time-stamped output (019fe16f's props.py writes assets/render_<time_ns>/ on every build)
        files = [q for q in files if not any(_STAMPED_PART.search(part) for part in q.relative_to(root).parts)]'''
s = s.replace(old, new, 1)
old2 = '''    t = re.sub(r"/[^\\s\\"'@]*?/twins/[^/\\s\\"'@]+/", "TWIN/", t)
    return t.encode()'''
assert old2 in s, "semantic tail not found"
new2 = '''    t = re.sub(r"/[^\\s\\"'@]*?/twins/[^/\\s\\"'@]+/", "TWIN/", t)
    # float noise (a regenerated asset re-derives the same numbers to the last bits) and formatting
    t = re.sub(r"-?\\d+\\.\\d+(?:[eE][-+]?\\d+)?", lambda m: f"{float(m.group(0)):.6g}", t)
    t = re.sub(r"[ \\t]+", " ", t)
    t = re.sub(r"\\s*\\n\\s*", "\\n", t)
    return t.encode()'''
s = s.replace(old2, new2, 1)
s = s.replace('''_TEXT_SUFFIXES = {''', '''import re as _re
_STAMPED_PART = _re.compile(r"_\\d{12,}$")
_TEXT_SUFFIXES = {''', 1)
tmp = p + ".tmp"
open(tmp, "w").write(s)
os.replace(tmp, p)
print("patched")
