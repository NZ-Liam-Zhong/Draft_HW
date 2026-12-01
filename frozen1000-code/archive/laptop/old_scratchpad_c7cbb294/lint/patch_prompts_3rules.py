import sys
anchor = "  the scene does not model, and liquids (not exportable).\n"
add = ("- (added 2026-11-09) scene.py that does not load fresh the way the exporter loads it: after an error the page can\n"
       "  keep serving its last good build, so trust the scene_load finding over the page; REPORT.md or FIDELITY.md giving\n"
       "  a material value (tri_ke, density, ...) that scene.py does not use (say what the code does, and why a value\n"
       "  changed); tall, narrow rigid things standing only on a soft piece (a stack on a liner drifts in Isaac: give it\n"
       "  rigid support under the liner or lay it on a broad face).\n")
for p in sys.argv[1:]:
    s = open(p).read()
    if "added 2026-11-09" in s:
        print(p, "already patched"); continue
    assert s.count(anchor) == 1, (p, s.count(anchor))
    open(p, "w").write(s.replace(anchor, anchor + add)); print(p, "patched")
