"""Prompt update for rss.latch (the electronic state latch, library backlog row 11). Applies to runner/prompt.md
(goes through str.format: braces doubled) and runner/prompt_mechanisms.md (single braces, as its device section).
Usage: python patch_prompt_latch.py runner/prompt.md runner/prompt_mechanisms.md   (backs up to *.bak_latch1106)"""
import shutil, sys

ANCHOR = "   machine was started\" uses a latching button or a switch.\n"
SECTION = """   **A device's electronic state** (a printer's or copier's sleep / wake, energy-saver or moon key; a machine's
   standby / ready): the key is a control as above, and the STATE it switches is an `rss.latch`. It reads the key and
   moves nothing: each press (after the key has come back) steps it to its next state, and its screen's look follows.
   - the key is an `rss.button` (a cap on its slide; momentary, no `latch=True`):
     `rss.latch("printer_power", button="<button name>", screen="<display part>")`;
   - the key is an articulated asset's own joint (`sleep_button`, `wake_button_joint`, `energy_saver_press`):
     `rss.latch("printer_power", joint="<asset>/<joint>", press=<q>, screen=...)` -- `press` is the joint coordinate
     a press passes, signed the way the key moves when pushed in (m for a slide, rad for a hinge: about 60 % of its
     travel, e.g. `press=.0018` on a 3 mm slide); give that joint a return spring (its `rss.JointSpec`
     `target_ke` at `q=0`) so it comes back;
   - a separate wake key and sleep key: `rss.latch("printer_power", sets=@"<wake button>": "awake", "<sleep button>":
     "asleep"%, screen=...)`.
   States are `("asleep", "awake")`, starting asleep (`states=`, `initial=` to change). `screen` names the display:
   an entity (`"display"`), a body (`"printer/panel"`) or one shape of an asset (`"printer/panel/lcd"`). By default
   it is dark while asleep and as built when awake; `looks=@"awake": (r, g, b)%` lights an unlit (dark) display
   instead -- build the display as it looks in the first frame. A dark colour on a textured screen blanks it.
   A wake-then-sleep task ends in the state it began in, so check it with its history, never with the final state
   alone: `@"measure": "mechanism_state", "args": @"a": "printer_power", "sequence": ["awake", "asleep"],
   "min_presses": 2%, "op": "==", "value": "asleep", "holds_at_start": false%` (`sim.mechanisms[name].reading(
   sequence=..., min_presses=...)` gives what it compares: `"pending"` until the presses happened). A task that
   only wakes it: `"value": "awake"`. No hand-written state helpers in scene.py for this.
"""


def apply(path):
    t = open(path).read()
    assert t.count(ANCHOR) == 1, (path, "anchor")
    assert "rss.latch" not in t, (path, "already has rss.latch")
    double = "prompt_mechanisms" not in path
    sec = SECTION.replace("@", "{{" if double else "{").replace("%", "}}" if double else "}")
    shutil.copy(path, path + ".bak_latch1106")
    open(path, "w").write(t.replace(ANCHOR, ANCHOR + sec))
    print(path, "updated", len(t), "->", len(t) + len(sec))


for p in sys.argv[1:]:
    apply(p)
