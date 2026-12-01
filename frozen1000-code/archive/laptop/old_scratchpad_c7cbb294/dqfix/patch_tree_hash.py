"""patch_tree_hash.py <dq.py>: make tree_hash compare semantic content (write-then-mv; idempotent)."""
import os, sys
p = sys.argv[1]
s = open(p).read()
old = '''        for f in files:
            h.update(str(f.relative_to(root)).encode()); h.update(f.read_bytes())'''
new = '''        for f in files:
            h.update(str(f.relative_to(root)).encode()); h.update(_semantic_bytes(f))'''
if "_semantic_bytes" in s:
    print("already patched"); sys.exit(0)
assert old in s, "tree_hash body not found"
helper = '''
_TEXT_SUFFIXES = {".usda", ".json", ".py", ".txt", ".mtl", ".obj"}


def _semantic_bytes(f: Path) -> bytes:
    """A file's bytes for the change check, with machine-specific absolute paths normalised: a twin whose scene
    code regenerates its USD assets on every build (9b0e9e45: make_printer -> printer.usda) writes the same content
    with this host's twin path in its asset references, which is not a change to the scene."""
    b = f.read_bytes()
    if f.suffix.lower() not in _TEXT_SUFFIXES:
        return b
    import re

    t = b.decode("utf-8", "replace")
    t = re.sub(r"@[^@\\n]*/assets/", "@ASSETS/", t)
    t = re.sub(r"/[^\\s\\"'@]*?/twins/[^/\\s\\"'@]+/", "TWIN/", t)
    return t.encode()

'''
s = s.replace(old, new).replace("\ndef tree_hash(", helper + "\ndef tree_hash(", 1)
tmp = p + ".tmp"
open(tmp, "w").write(s)
os.replace(tmp, p)
print("patched")
