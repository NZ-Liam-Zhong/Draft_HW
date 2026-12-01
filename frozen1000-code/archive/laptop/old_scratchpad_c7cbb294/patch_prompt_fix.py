import shutil
R = "/autodl-fs/data/rss/shared/rss_real2sim_pipeline/runner/"
SEC = """## Removing things and softening materials (rule of 2026-11-06)

Fix a failing check by moving, re-seating, re-spacing, re-stacking or giving a thing the right contact shape first.
- Background clutter may be left out or removed when that does not work: only things not named in task.json or in
  any mechanism and never touched in the clip, at most 10% of the things in the scene. Name each one and why in
  REPORT.md.
- Do not soften a material to pass a check while building: give each material its real stiffness. (A later repair
  session may soften by at most 3x, recorded; that is its decision, not the build's.)

"""
for f in ("prompt.md", "prompt_mechanisms.md"):
    p = R + f; s = open(p).read()
    if "Removing things and softening materials" in s:
        print(f, "already"); continue
    shutil.copy(p, p + ".bak_fixrules1106")
    anchor = "## What you deliver (in this folder)"
    if anchor in s:
        s = s.replace(anchor, SEC + anchor, 1)
    else:
        s = s.rstrip("\n") + "\n\n" + SEC
    open(p, "w").write(s); print(f, "patched", "(before deliverables)" if anchor in open(p).read() else "(appended)")
