import sys
p = sys.argv[1] + "/domains/articulated/entity.py"; s = open(p).read()
old = '''        for state in (pipeline.state_0, pipeline.state_1):
            if state is None:
                continue
            block = state.joint_q[q0 + shift_q : q1 + shift_q]'''
new = '''        for state in (pipeline.state_0, pipeline.state_1):
            if state is None:
                continue
            if q1 <= q0:  # no coordinates of its own (a fixed-base asset with no joints): warp rejects an empty slice
                if d1 > d0:
                    state.joint_qd[d0 + shift_d : d1 + shift_d].zero_()
                continue
            block = state.joint_q[q0 + shift_q : q1 + shift_q]'''
assert s.count(old) == 1; s = s.replace(old, new, 1)
old2 = '''            state.joint_qd[d0 + shift_d : d1 + shift_d].zero_()
        targets'''
new2 = '''            if d1 > d0:
                state.joint_qd[d0 + shift_d : d1 + shift_d].zero_()
        targets'''
assert s.count(old2) == 1; s = s.replace(old2, new2, 1)
old3 = '''        if targets is not None and self._driven:'''
new3 = '''        if targets is not None and self._driven and q1 > q0:'''
assert s.count(old3) == 1; s = s.replace(old3, new3, 1)
open(p, "w").write(s); print("patched", p)
