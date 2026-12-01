import sys
p = sys.argv[1]; s = open(p).read()
old = "SOFT_COLLIDER_SMOOTHING_M = 2.0e-5"
assert s.count(old) == 1
s = s.replace(old, "SOFT_COLLIDER_SMOOTHING_M = 1.0e-4")
old2 = """and every stack packs at or inside the surface. Capped, a stack rests in contact 8-15 um deep (15 pads at 2e-5 m),
as still as before."""
assert s.count(old2) == 1
s = s.replace(old2, """and every stack packs at or inside the surface. Capped at 1e-4 m, 019fe9aa's stacks rest 0.023-0.049 mm deep (0.05-0.10
at its 0.2 mm), as still as before (worst drift 1.19 mm in 100 steps). A lower cap rests closer (2e-5 m: 8-15 um) but
is stiff at impact: 019fe9aa's near-stack top pad, wedged under a static shell, was left 4 mm up after the settle at
2e-5 and 5e-5 m and dropped 4.3 mm in the next 100 steps (a rest-gate failure); 1e-4 m left it 0.19 mm. Note a
15-pad drop from 2.2 mm gaps tunnelled one pad into another at every smoothing from 2e-5 to 2e-4 m but 0: author
stacks in contact, not apart.""")
open(p, "w").write(s)
print("ok")
