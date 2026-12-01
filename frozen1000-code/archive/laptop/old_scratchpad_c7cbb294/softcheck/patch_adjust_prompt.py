import sys
p = sys.argv[1]; t = open(p).read()
assert "contact distance" not in t
old = """- a stack or pile of soft objects that slumps: space the layers by the material's thickness, or reduce how many lie on
  top of each other only if the clip allows;"""
assert old in t
new = """- a stack or pile of soft objects that slumps, slides or bursts: authored spacing alone does NOT help, because the
  scene's construction settle re-packs soft layers to the soft solver's own contact distance, while Isaac keeps
  every soft piece 0.5 mm from everything (touching soft pieces need ~1.0 mm). Raise the soft contact distance in
  the scene's soft settings so settled layers stay >= ~1 mm apart: the VBD backend's particle_self_contact_radius
  (and its margin) to ~0.0006-0.0011, the soft material's particle_radius to ~0.0006 where it is smaller, or
  contact_padding/contact_threshold ~0.0012 for SuperDex soft bodies; then space layers by at least that;
- a soft piece built from a mesh of long thin sliver triangles (a fan from a few corner points) is unstable in Isaac:
  say so in REPORT.md (re-meshing is done outside your session);"""
t = t.replace(old, new, 1)
t = t.replace("""FAILS the Isaac check. What failed there: {mechanisms_hint}""",
"""FAILS the Isaac check. The check now also fails a soft piece whose largest point MOVES more than 100 mm at rest
(150 mm relaxed), not only one that drops: sliding, bursting stacks and flying pieces fail. What failed there: {mechanisms_hint}""", 1)
open(p, "w").write(t); print("patched")
