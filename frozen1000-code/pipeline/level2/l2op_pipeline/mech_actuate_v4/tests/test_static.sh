#!/bin/bash
# static checks (no Isaac): both python files compile, driver parses args, verdict set is the brief's five.
set -e; D=$(cd "$(dirname "$0")/.." && pwd)
python3 -m py_compile "$D/mech_actuate.py" "$D/mech_actuate_routine.py" "$D/mact_source.py" "$D/mact_vote.py" "$D/mact_collect.py"
bash -n "$D/mact4_job.sh"; bash -n "$D/mact4_queue.sh"
python3 -I "$D/tests/test_source.py"
python3 -I "$D/tests/test_vote.py" "$D"
python3 -I "$D/tests/test_collect.py" "$D"
python3 -I "$D/tests/test_v4.py" "$D"
python3 -I "$D/tests/test_slerp.py" "$D"
python3 -I "$D/tests/test_drive.py" "$D"
python3 "$D/mech_actuate.py" --help >/dev/null
for v in WORKS NO_CHANGE DOESNT_HOLD BREAKS NOT_ACTUATABLE; do grep -q "\"$v\"" "$D/mech_actuate_routine.py"; done
grep -q "except MechBudget" "$D/mech_actuate_routine.py"; grep -q "MACT_MECH_WALL_S" "$D/mech_actuate.py"
echo OK
