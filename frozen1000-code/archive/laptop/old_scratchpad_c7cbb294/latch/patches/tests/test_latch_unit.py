"""Unit test of rss.latch: the spec's validation and descriptor, and the toggle logic (press past the threshold,
hysteresis, presses, events, reading(sequence, min_presses), looks, reset, set_state). No simulator: a stand-in
model with the arrays the stepper reads. Usage: python test_latch_unit.py"""
import json, sys
import numpy as np
import robosimstudio as rss
from robosimstudio.core.mechanisms import Mechanism, Mechanisms
from robosimstudio.specs.mechanism import SCREEN_OFF

results = {}


def check(name, ok, **info):
    results[name] = {"ok": bool(ok), **info}
    print(("PASS " if ok else "FAIL ") + name, json.dumps(info, default=str))


def raises(fn):
    try:
        fn()
    except (ValueError, KeyError) as e:
        return str(e)
    return None


class Arr:
    def __init__(self, a):
        self.a = np.asarray(a)

    def numpy(self):
        return self.a.copy()

    def assign(self, v):
        self.a[...] = np.asarray(v)


class Model:
    def __init__(self, n_shapes=4):
        self.body_mass = Arr(np.ones(3))
        self.body_inertia = Arr(np.tile(np.eye(3) * 1e-3, (3, 1, 1)))
        self.shape_color = Arr(np.array([[0.2, 0.3, 0.4], [1.0, 1.0, 1.0], [0.5, 0.5, 0.5], [0.9, 0.1, 0.1]], np.float32))


class State:
    def __init__(self, q):
        self.body_q = Arr(np.tile([0, 0, 0, 0, 0, 0, 1.0], (3, 1)))
        self.joint_q = Arr(np.array([q, 0.0]))


# ---- spec validation
spec = rss.latch("printer_power", joint="control_panel/sleep_button", press=-0.05, screen="control_panel/panel/ui_graphic")
check("spec_defaults", spec.type == "latch" and spec.states == ("asleep", "awake") and spec.initial_state == "asleep"
      and spec.release == -0.025 and spec.look == {"asleep": SCREEN_OFF, "awake": None} and spec.a == "control_panel",
      states=spec.states, release=spec.release, look=spec.look)
bad = {
    "no_key": lambda: rss.latch("x"),
    "both_keys": lambda: rss.latch("x", joint="a/b", button="c"),
    "joint_without_press": lambda: rss.latch("x", joint="a/b"),
    "joint_not_entity_slash_joint": lambda: rss.latch("x", joint="ab", press=0.01),
    "joint_bad_spec_direct": lambda: rss.MechanismSpec(name="x", type="latch", a="", b="q", initial_state="asleep",
                                                       source="q", source_kind="joint", press=0.01),
    "release_wrong_side": lambda: rss.latch("x", joint="a/b", press=0.01, release=-0.001),
    "release_past_press": lambda: rss.latch("x", joint="a/b", press=0.01, release=0.02),
    "button_with_press": lambda: rss.latch("x", button="k", press=0.01),
    "looks_unknown_state": lambda: rss.latch("x", button="k", screen="p", looks={"on": (1, 1, 1)}),
    "looks_without_screen": lambda: rss.latch("x", button="k", looks={"awake": (1, 1, 1)}),
    "looks_bad_colour": lambda: rss.latch("x", button="k", screen="p", looks={"awake": (2, 1, 1)}),
    "initial_not_a_state": lambda: rss.latch("x", button="k", initial="off"),
    "duplicate_states": lambda: rss.latch("x", button="k", states=("a", "a")),
    "other_type_with_screen": lambda: rss.MechanismSpec(name="s", type="snap", a="a", b="b", initial_state="snapped",
                                                         pos_tol=0.002, rot_tol=0.1, screen=("p",)),
}
msgs = {k: raises(f) for k, f in bad.items()}
check("spec_refuses_bad_input", all(msgs.values()), messages=msgs)
three = rss.latch("copier", button="k", states=("off", "standby", "ready"), initial="standby")
check("spec_cycle_of_three", three.next_state("standby") == "ready" and three.next_state("ready") == "off",
      states=three.states)
d = spec.descriptor(bodies=("/root/a", "/root/b"), joints={"source": ["/root/Joints/sleep_button"]})
src = d["params"]["source"]
check("descriptor", d["type"] == "latch" and d["break"] is None and d["initial_state"] == "asleep"
      and d["states"] == {"asleep": {"joints": []}, "awake": {"joints": []}} and src["joint"] == "/root/Joints/sleep_button"
      and src["press_q"] == -0.05 and src["pressed_when"] == "q <= press_q" and d["triggers"]["toggle"]["cycle"] == ["asleep", "awake"]
      and json.loads(json.dumps(d)) == d, descriptor=d)

# ---- toggle logic on a joint key (pressed toward negative q), screen = shapes 1 and 3
model = Model()
m = Mechanism(spec=spec, body_a=0, body_b=1, row=-1, rel_pose=np.array([0, 0, 0, 0, 0, 0, 1.0]),
              rows=dict.fromkeys(spec.states, ()), joint=0, coord=0, dof=0, screen_shapes=np.array([1, 3]))
M = Mechanisms(model, [m])
col = lambda: model.shape_color.a[[1, 3]].tolist()
check("initial_look_dark", np.allclose(model.shape_color.a[[1, 3]], SCREEN_OFF, atol=1e-6) and m.state == "asleep"
      and np.allclose(model.shape_color.a[[0, 2]], [[0.2, 0.3, 0.4], [0.5, 0.5, 0.5]]) and not m.joined, colors=col())
trace = []
for q in [0, -0.02, -0.049, -0.051, -0.08, -0.06, -0.03, -0.051, -0.02, -0.0, -0.06, -0.01, -0.07, 0.0]:
    M.after(State(q), 0.01)
    trace.append((q, m.state, m.presses))
# -0.051 press1 awake; held (-0.08, -0.06) no change; -0.03 not yet released (release -0.025); -0.051 no new press;
# -0.02 released; -0.06 press2 asleep; -0.01 released; -0.07 press3 awake; 0.0 released
want = ["asleep", "asleep", "asleep", "awake", "awake", "awake", "awake", "awake", "awake", "awake", "asleep", "asleep",
        "awake", "awake"]
check("toggle_with_hysteresis", [s for _, s, _ in trace] == want and m.presses == 3, trace=trace)
check("look_follows_state", m.state == "awake" and np.allclose(model.shape_color.a[[1, 3]], [[1, 1, 1], [0.9, 0.1, 0.1]]),
      colors=col())
check("events", [e[1:] for e in m.events] == [("asleep", "awake"), ("awake", "asleep"), ("asleep", "awake")],
      events=m.events)
# reading(): history-aware
check("reading_sequence", m.reading(sequence=("awake", "asleep"), min_presses=2) == "awake"
      and m.reading(sequence=("awake", "asleep", "awake", "asleep")) == "pending" and m.reading(min_presses=4) == "pending",
      a=m.reading(sequence=("awake", "asleep"), min_presses=2))
M.reset()
check("reset", m.state == "asleep" and m.presses == 0 and not m.events and np.allclose(model.shape_color.a[[1, 3]], SCREEN_OFF)
      and m.reading(sequence=("awake", "asleep"), min_presses=2) == "pending", colors=col(), state=m.state)
M.set_state("printer_power", "awake")
check("set_state", m.state == "awake" and np.allclose(model.shape_color.a[[1, 3]], [[1, 1, 1], [0.9, 0.1, 0.1]]), colors=col())
M.reset()
# wake then sleep: the check value "asleep" holds at the start, but the history reading does not
for q in [0, -0.06, 0, -0.06, 0]:
    M.after(State(q), 0.01)
check("wake_then_sleep_cycle", m.state == "asleep" and m.reading(sequence=("awake", "asleep"), min_presses=2) == "asleep",
      events=m.events, presses=m.presses)
check("report", M.report()["printer_power"]["presses"] == 2 and M.report()["printer_power"]["type"] == "latch",
      report=M.report()["printer_power"])

# ---- a latch on a button: counts the button's presses (positive-q key)
bspec = rss.button("power_key", "cap", on="printer", travel=0.003, press_force=3.0)
lspec = rss.latch("printer_state", button="power_key", screen="lcd", looks={"asleep": (0.02, 0.02, 0.02), "awake": (0.3, 0.7, 0.9)})
model = Model()
bm = Mechanism(spec=bspec, body_a=-1, body_b=1, row=-1, rel_pose=np.array([0, 0, 0, 0, 0, 0, 1.0]),
               rows=dict.fromkeys(bspec.states, ()), joint=0, coord=0, dof=0)
lm = Mechanism(spec=lspec, body_a=-1, body_b=1, row=-1, rel_pose=np.array([0, 0, 0, 0, 0, 0, 1.0]),
               rows=dict.fromkeys(lspec.states, ()), joint=0, coord=0, dof=0, screen_shapes=np.array([2]))
M = Mechanisms(model, [bm, lm])
seq = []
for q in [0, 0.002, 0.0025, 0.0005, 0.0, 0.0028, 0.0, 0.0029, 0.0]:
    M.after(State(q), 0.01)
    seq.append((q, bm.state, lm.state, model.shape_color.a[2].round(3).tolist()))
check("latch_on_button", [s[2] for s in seq] == ["asleep", "awake", "awake", "awake", "awake", "asleep", "asleep", "awake", "awake"]
      and bm.presses == 3 and lm.presses == 3 and seq[1][1] == "pressed" and np.allclose(seq[1][3], [0.3, 0.7, 0.9])
      and np.allclose(seq[5][3], [0.02, 0.02, 0.02]), trace=seq)
M.reset()
check("latch_on_button_reset", lm.state == "asleep" and lm.seen == {} and lm.presses == 0, state=lm.state)

# ---- separate wake and sleep keys (sets=): each press puts it in that key's state
wk = rss.button("wake_key", "wcap", on="printer", travel=0.003, press_force=3.0)
sk = rss.button("sleep_key", "scap", on="printer", travel=0.003, press_force=3.0)
ls = rss.latch("printer_state", sets={"wake_key": "awake", "sleep_key": "asleep"}, screen="lcd")
bad2 = {"sets_unknown_state": raises(lambda: rss.latch("x", sets={"k": "on"})),
        "sets_key_twice": raises(lambda: rss.latch("x", button="k", sets={"k": "awake"}))}
model = Model()


class State2(State):
    def __init__(self, qw, qs):
        super().__init__(0.0)
        self.joint_q = Arr(np.array([qw, qs]))


mk = lambda s, c: Mechanism(spec=s, body_a=-1, body_b=1, row=-1, rel_pose=np.array([0, 0, 0, 0, 0, 0, 1.0]),
                            rows=dict.fromkeys(s.states, ()), joint=c, coord=c, dof=c)
wm, sm = mk(wk, 0), mk(sk, 1)
lm = mk(ls, 0); lm.screen_shapes = np.array([1])
M = Mechanisms(model, [wm, sm, lm])
seq = []
for qw, qs in [(0, 0), (0, 0.0025), (0, 0), (0.0025, 0), (0, 0), (0.0025, 0), (0, 0), (0, 0.0025), (0, 0)]:
    M.after(State2(qw, qs), 0.01)
    seq.append(lm.state)
# sleep while asleep: stays; wake: awake; wake again: stays awake; sleep: asleep
check("sets_wake_and_sleep_keys", seq == ["asleep", "asleep", "asleep", "awake", "awake", "awake", "awake", "asleep", "asleep"]
      and lm.presses == 4 and lm.reading(sequence=("awake", "asleep")) == "asleep" and all(bad2.values())
      and ls.descriptor()["triggers"].keys() == {"set:wake_key", "set:sleep_key"}, trace=seq, presses=lm.presses, bad=bad2,
      triggers=list(ls.descriptor()["triggers"]))

ok = all(r["ok"] for r in results.values())
print(json.dumps({"all_ok": ok, "n": len(results)}))
sys.exit(0 if ok else 1)
