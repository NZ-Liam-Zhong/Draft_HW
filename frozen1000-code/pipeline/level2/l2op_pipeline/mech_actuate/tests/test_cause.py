import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from mact_cause import classify, state_ev
def ev(**k): return state_ev(k.pop("m"), k.pop("w", ""))
m_grav = {"verdict": "BREAKS", "break_force_n": 15, "phases": [{"phase": "hold_joined_gravity", "ok": False, "t": 0.002, "dp_max_mm": {"a": 3.3}, "runtime": {"events": [{"event": "break"}]}}]}
assert classify("plug", "BREAKS", {"start": ev(m=m_grav)})[:2] == ("SCENE", "breaks_at_load")
m_half = {"verdict": "BREAKS", "break_force_n": 3, "phases": [{"phase": "hold_joined_0.5x", "ok": False, "t": 0.2}]}
assert classify("snap", "BREAKS", {"goal": ev(m=m_half)})[:2] == ("SCENE", "snap_breaks_below_half")
far = {"verdict": "NO_CHANGE", "phases": [{"phase": "close", "ok": False}]}
assert classify("plug", "NO_CHANGE", {"start": ev(m=far, w="servo did not move it out (stopped 924.8-924.8 mm short of the 2 cm pre-pose, cap up to 300.0 N)")})[:2] == ("TOOL", "servo_prepose_far")
assert classify("snap", "NO_CHANGE", {"start": ev(m=far, w="servo did not move it out (stopped 20.0-20.0 mm short of the 2 cm pre-pose)")})[0] == "UNSURE"
assert classify("latch", "NOT_ACTUATABLE", {"start": ev(m={"verdict": "NOT_ACTUATABLE"}, w="driven by its button (see button verdict)")})[0] == "TOOL"
assert classify("screw", "NOT_RUN", {})[:2] == ("TOOL", "budget")
print("test_cause OK")
