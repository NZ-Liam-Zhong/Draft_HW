# mech_runtime merged: f7c screw clamp (f140d80a) + l2op switch controller (970b66b1), base live 25d55477
mech_runtime.py bb413d1f = git merge-file (base 25d55477) of switch 970b66b1 and clamp f140d80a. No conflicts.
Check: diff(base, switch) == diff(clamp, merged) and diff(base, clamp) == diff(switch, merged), line for line,
so both hunks are intact and nothing else changed. py_compile OK.
Files: mech_runtime.py (merged), mech_runtime.clamp_f140d80a.py, mech_runtime.switch_970b66b1.py, merged_on_25d55477.diff.
Sim validation: pool jobs (mech_actuate) on 45889e3c (switch) + 8e0ce819 (clamp) with a dev toolkit that carries this file.
