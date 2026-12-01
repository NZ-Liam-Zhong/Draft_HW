import sys;p=sys.argv[1];s=open(p).read()
old="""                      at=(-0.025+i*.002,0.0,0.0170+i*.034),
                      quat=(0,0,math.sin(.175),math.cos(.175)),"""
assert s.count(old)==1
s=s.replace(old,"""                      at=_STACK_AT[i],
                      quat=(0,0,0,1),""")
anchor="free_names=[]\nfor i in range(5):"
assert s.count(anchor)==1
s=s.replace(anchor,"""# fixer1ah (rest gate, 2026-11-14): the expanded stock_pouch shells (33 mm) hold their shape in RoboSimStudio but
# flatten under load in Isaac (one 5-high stack: each pouch above sinks ~19 mm more, top 77 mm > the 50 mm rest
# limit; a longer RSS settle does not change it). The empty targets are now two short flat stacks side by side in
# the same central patch (3 + 2, yaw 0 so both fit between the bins), same pitch, entity, material and seal.
_STACK_AT = [(-0.025 + k * .002, -0.07, 0.0170 + k * .034) for k in range(3)] + \\
            [(-0.025 + k * .002, 0.07, 0.0170 + k * .034) for k in range(2)]
"""+anchor)
open(p,"w").write(s); print("ok")
