"""Copy three NAS printer twins (no run/) and add an rss.latch to each: the retrofit the lane would make.
Usage: python make_scenes.py <orig dir> <out dir>"""
import json, shutil, sys
from pathlib import Path

orig, out = Path(sys.argv[1]), Path(sys.argv[2])


def edit(p, pairs):
    t = p.read_text()
    for old, new in pairs:
        assert t.count(old) == 1, (p, old[:80], t.count(old))
        t = t.replace(old, new)
    p.write_text(t)


def task_edit(p, fn):
    t = json.loads(p.read_text())
    fn(t)
    p.write_text(json.dumps(t, indent=2))


CYCLE = lambda name: {"measure": "mechanism_state", "args": {"a": name, "sequence": ["awake", "asleep"], "min_presses": 2},
                      "op": "==", "value": "asleep", "hold_s": 1.0, "holds_at_start": False}

# A: the key is the control panel asset's own hinge (sleep_button, +-10 deg, no spring); the screen is the panel's
# textured ui_graphic. The key gets a return spring (its drive at q=0) and the latch reads it.
sid = "egoinfinity__2e22c742133f4828a66e53838d0c9179"
d = out / sid / "twin"
shutil.rmtree(d.parent, ignore_errors=True); shutil.copytree(orig / sid / "twin", d)
edit(d / "scene.py", [
    ("rss.JointSpec(name='sleep_button',q=0.,damping=.01,friction=.001,armature=.00001,target_ke=0.,target_kd=0.))))",
     "rss.JointSpec(name='sleep_button',q=0.,damping=.01,friction=.001,armature=.00001,target_ke=.5,target_kd=.002))))\n"
     "# The panel's electronic state: each press of the sleep/wake key (its hinge past 0.04 rad, back under 0.015) toggles\n"
     "# asleep / awake; the panel's display graphic is dark while asleep and shows its artwork when awake.\n"
     "scene.add(rss.latch('printer_power', joint='control_panel/sleep_button', press=-.04, release=-.015,\n"
     "    screen='control_panel/panel/ui_graphic'))"),
])
def fa(t):
    c = t["success"]["checks"]
    t["success"]["checks"] = [x for x in c if not (x["measure"] == "joint_position" and x["args"].get("joint") == "sleep_button")]
    t["success"]["checks"].append(CYCLE("printer_power"))
task_edit(d / "task.json", fa)

# B: a latching rss.button on a static panel; the slab display never changed. The button becomes momentary
# (renamed), the latch takes the name the task checks, and the display lights while awake.
sid = "egoinfinity__Video_19ca7eaac0d2"
d = out / sid / "twin"
shutil.rmtree(d.parent, ignore_errors=True); shutil.copytree(orig / sid / "twin", d)
edit(d / "scene.py", [
    ("scene.add(rss.button('printer_sleep','sleep_key',on='control_panel',travel=.003,press_force=3.5,latch=True,states=('asleep','awake')))",
     "scene.add(rss.button('printer_sleep_key','sleep_key',on='control_panel',travel=.003,press_force=3.5))\n"
     "# The printer's electronic state: each press of the key toggles asleep / awake; the display lights when awake.\n"
     "scene.add(rss.latch('printer_sleep', button='printer_sleep_key', screen='display',\n"
     "    looks={'asleep': None, 'awake': (.42, .62, .72)}))"),
])
def fb(t):
    for x in t["success"]["checks"]:
        if x["args"].get("a") == "printer_sleep":
            x["args"].pop("history", None)
            x["args"].update(sequence=["awake", "asleep"], min_presses=2)
task_edit(d / "task.json", fb)

# C: separate wake and sleep keys, each a latching button with made-up states; the state was derived in helper
# functions. The keys become momentary buttons and one latch is put awake / asleep by them (sets=).
sid = "egoinfinity__9b910aa3bfdd482faac19d53429aa36a"
d = out / sid / "twin"
shutil.rmtree(d.parent, ignore_errors=True); shutil.copytree(orig / sid / "twin", d)
edit(d / "scene.py", [
    ("scene.add(rss.button('wake_request','wake_key',on='control_panel',travel=.003,press_force=3.5,\n"
     "                     latch=True,states=('not_requested','wake_requested')))",
     "scene.add(rss.button('wake_request','wake_key',on='control_panel',travel=.003,press_force=3.5))"),
    ("scene.add(rss.button('sleep_request','sleep_key',on='control_panel',travel=.003,press_force=3.0,\n"
     "                     latch=True,states=('not_requested','sleep_requested')))",
     "scene.add(rss.button('sleep_request','sleep_key',on='control_panel',travel=.003,press_force=3.0))\n"
     "# The printer's electronic state: the wake key wakes it, the sleep key puts it to sleep; the screen lights when awake.\n"
     "scene.add(rss.latch('printer_state', sets={'wake_request': 'awake', 'sleep_request': 'asleep'}, screen='screen',\n"
     "    looks={'asleep': None, 'awake': (.40, .58, .66)}))"),
])
def fc(t):
    c = t["success"]["checks"]
    t["success"]["checks"] = [x for x in c if x["args"].get("a") not in ("wake_request", "sleep_request")]
    t["success"]["checks"].append(CYCLE("printer_state"))
task_edit(d / "task.json", fc)
print("ok")
