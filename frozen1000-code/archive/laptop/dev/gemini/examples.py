"""Worked examples for retrofit briefs: one correct retrofit per mechanism kind, from Codex's Restart 2 test retrofits
(all passed Isaac strict and were reviewed). Shown to the agent as 'an example from a DIFFERENT scene' -- adapt names
and values to this scene; do not copy them."""

HEAD = ("EXAMPLE of a correct retrofit of this kind, from a DIFFERENT scene (its names and numbers are that scene's: "
        "adapt them to this one, do not copy them):")

EX = {
"plug": """Task there: unplug a charger from a wall outlet. Its scene had the charger as a free body seated in the outlet.
  physics: rss.MUJOCO_500HZ (with the scene's own collision settings kept)
  scene.add(rss.plug('charger_outlet_plug', 'charger', 'socket_cavity_back', break_force=12., insert_axis=(0., -1., 0.)))
     # insert_axis = the way the plug comes OUT of the port, in the socket's frame; break_force from a hand's pull
  task.json: {"measure": "mechanism_state", "args": {"a": "charger_outlet_plug"}, "op": "==", "value": "unplugged", ...}
  REPORT: why it is a plug, the force (12 N > 3x the charger's weight), the axis.""",
"seal": """Task there: fill zip-lock pouches with soft hair ties and press each closed.
  physics: rss.SEAL_500HZ.with_backend("bag", host).with_backend("soft", host)...   (bags on SuperDex)
  for each pouch: scene.add(rss.seal(f"{name}_seal", name, break_force=2.0, points=3, state="closed"))
     # state = the mouth as the clip's FIRST frame shows it ("open" for an empty pouch the task fills and closes)
  task.json: one check per pouch: {"measure": "mechanism_state", "args": {"a": "pouch_1_seal"}, "op": "==", "value": "closed"}
ANOTHER example, rigid contents: zip bags holding rigid ring cases. The agent added the seals, tested them, saw the
  rigid cases fall through / get thrown out, REMOVED the seals, kept the bags, and wrote this as a known limit in REPORT;
  it still added what did work (rss.snap latches on the cases' lids) with their mechanism_state checks.""",
"adhesive": """Task there: peel a label off a roll and stick it on a key-fob device (also a bag opened).
  physics: rss.SEAL_500HZ with the paper/cloth backends the scene uses
  scene.add(rss.stick('third_label_adhesive', 'third_label', on='third_device', break_force=.05, hold=100., state='peeled'))
     # state = as in the first frame: a label not yet on the device starts 'peeled'; one already stuck starts 'stuck'
  task.json: {"measure": "mechanism_state", "args": {"a": "third_label_adhesive"}, "op": "==", "value": "stuck"}
  Note: an existing rss.tape(..., stuck=False) is NOT a replacement for rss.stick when the task sticks it on: add the stick.""",
"device": """Task there (1): press a lathe's green release button, withdraw the shaft. A release button springs back:
  scene.add(rss.button('chuck_release_button', 'release_button', on='release_button_housing', travel=.005, press_force=8.0, axis=(0,0,1)))
     # momentary (no latch): 'pressed' while held, 'released' after; the cap is a free body, the housing static
  task.json: "pressed" during the press phase, then "released"; the chuck itself is not modelled (said in REPORT)
Task there (2): a printer's Start key (momentary) and its Energy Saver key, which really toggles the printer:
  scene.add(rss.button('start_control', 'start_button', on='start_button_socket', travel=.003, press_force=4.0))
  scene.add(rss.button('energy_saver_control', 'energy_saver_button', on='energy_saver_button_socket', travel=.003,
                       press_force=4.0, latch=True, states=('energy_saver', 'awake'), state='energy_saver'))
     # latch=True ONLY because that key physically toggles; states named as the task speaks of them""",
}
EX["plug+snap"] = EX["plug"]; EX["snap+plug"] = EX["plug"]


def example_for(kind: str) -> str:
    parts = [k for k in kind.replace("+", " ").split() if k in EX]
    if not parts:
        return ""
    return HEAD + "\n" + "\n".join(EX[p] for p in dict.fromkeys(parts))
