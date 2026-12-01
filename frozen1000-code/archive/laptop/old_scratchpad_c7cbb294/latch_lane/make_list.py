"""Build the latch lane's retrofit list (scene_id, instruction, mechanisms_hint, expect) from the scene-maker feedback
CSV (category screen, cohort rss, minus the 'no screen step' rows) and the delivered scene.py/task.json copies in
scenes/. Order: (a) latching rss.button, (b) separate wake + sleep keys, (c) asset-joint keys, (d) no key.
Usage: python3 -I make_list.py <feedback.csv> <scenes dir> <out list.csv>"""
import csv, json, re, sys
from pathlib import Path

fb, scenes, outp = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
rows = [r for r in csv.DictReader(open(fb)) if r["category"] == "screen" and r["cohort"] == "rss"
        and "no screen step" not in r["our_note"]]

B = {"9b910aa3", "ae9b57fe", "b7cbb1f6", "Video_08923159b4a5", "Video_244f1081cd78", "Video_5a38132d72f2",
     "Video_9eba786d8f42", "Video_6c04ec793c86", "Video_66ed00a96264"}
C = {"2e22c742": "control_panel/sleep_button", "Video_acf205bdf0b8": "printer/energy_saver_press",
     "Video_35798a62f128": "printer/energy_button_travel", "Video_766a08c9787c": "printer/sleep_button_press",
     "Video_7bf4915c4e73": None, "Video_f71231a981eb": None, "Video_02f8502001d5": None}
D = {"384413e6", "44184bd0", "4ab7e2da", "54e41b59", "Video_68bc5aced4a6", "Video_6eb7adb30023", "Video_a9cc3bdc3608",
     "c1026f6a", "f800d455", "z119"}
# a copier whose screen step is starting a copy (no sleep/wake): the start key's latch has its own states
SPECIAL = {"egoinfinity__Video_671ef2195d99": (
    "has three latching keys made in a loop (`rss.button(name+'_button', name, on='control_panel', axis=(0,0,-1), "
    "travel=.0025, press_force=3.5, latch=True)` for start_black, start_color, power); the task's screen step is "
    "starting a black-and-white copy (start_black_button, checked 'on')",
    "1. Make only start_black's key momentary and rename it start_black_key (keep start_color and power as they are), "
    "and add rss.latch('start_black_button', button='start_black_key', states=('ready', 'copying'), screen=<the "
    "display>, looks=...) so the task's check keeps its name; its check becomes value 'copying' with sequence "
    "['copying'] and min_presses 1 (this one task uses these two states instead of asleep/awake; in steps 2-3 read "
    "'ready' for asleep and 'copying' for awake).\n")}
FIRST = ["egoinfinity__Video_19ca7eaac0d2"]  # the latch developer's own test conversion (b): highest confidence


def short(sid):
    s = sid.split("__", 1)[1]
    return s if s.startswith("Video_") else s[:8] if not s.startswith("z119") else "z119"


def cat(sid):
    k = short(sid)
    return "b" if k in B else "c" if k in C else "d" if k in D else "a"


def buttons(sc):
    """Each rss.button(...) call: (name, cap, the call text)."""
    out = []
    for m in re.finditer(r"rss\.button\(", sc):
        depth, i = 0, m.start() + len("rss.button")
        while i < len(sc):
            depth += (sc[i] == "(") - (sc[i] == ")"); i += 1
            if depth == 0:
                break
        call = sc[m.start():i]
        a = re.findall(r"""['"]([^'"]+)['"]""", call)
        out.append((a[0] if a else "?", a[1] if len(a) > 1 else "?", " ".join(call.split())))
    return out


def checks_on(task, names):
    out = []
    def walk(x):
        if isinstance(x, dict):
            if x.get("measure") == "mechanism_state" and (x.get("args") or {}).get("a") in names:
                out.append({k: x[k] for k in ("measure", "args", "op", "value") if k in x})
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(task)
    return out


COMMON_HEAD = ("TARGETED PASS (2026-11-06, user-approved): the printer's ELECTRONIC STATE. The delivered twin {now}; "
               "nothing in it is an awake/asleep state and its screen never changes. RoboSimStudio now has rss.latch "
               "(rules below: 'A device's electronic state'). In THIS pass you may change exactly the following and "
               "nothing else (no other mechanism, pose, size, material, camera or task step). Nobody can answer a "
               "question during this session: when a step cannot be done within these limits, do what can be done, "
               "say why in REPORT.md and finish.\n")
COMMON_TAIL = (
    "{n}. The latch's task.json check, one mechanism_state check by the latch's name, chosen from the task text: wake "
    "then sleep (ends as it began) -> {{\"measure\": \"mechanism_state\", \"args\": {{\"a\": \"<latch>\", \"sequence\": "
    "[\"awake\", \"asleep\"], \"min_presses\": 2}}, \"op\": \"==\", \"value\": \"asleep\", \"holds_at_start\": false}}; "
    "only wake -> sequence [\"awake\"], min_presses 1, value \"awake\"; a printer that starts awake and is put to sleep "
    "-> initial='awake' on the latch, sequence [\"asleep\"], value \"asleep\". Use the latch's default states "
    "(\"asleep\", \"awake\"): rewrite the old check's values ('sleep', 'sleeping', 'off', 'on', 'in_sleep_mode', ...) to "
    "these, drop ad-hoc args (history, required_sequence, ...) and any hand-written state helper in scene.py that only "
    "served this check (e.g. task_observations). Every other check stays as it is.\n"
    "{n1}. screen= the printer's own display (its LCD / touch panel entity or the asset shape, not a phone's screen, a "
    "label or the bezel). Its first-frame look decides: built dark (near-black colour, no artwork) -> looks="
    "{{'asleep': None, 'awake': (r, g, b)}} with the lit colour of the clip's lit screen; built showing its lit "
    "artwork/texture -> no looks (dark while asleep, as built when awake) and say whether the first frame really is "
    "lit. The latch's initial state must match the first frame. If the printer's LCD exists only inside a textured "
    "panel artwork (a plain display shape is hidden behind it, or there is none), add one thin static slab exactly over "
    "the artwork's LCD area, about 0.3 mm in front of it, not touching the key, coloured like that LCD in the first "
    "frame, and make it the screen=; never edit or split the artwork asset.\n"
    "{n2}. Self-test, all must PASS before you finish (run in this folder): "
    "`OUT=$PWD/run/latch_test /home/rss/latch1/robosimstudio/.venv/bin/python /home/rss/latch1/tools/latch_scene_test.py "
    "$PWD <latch name>{key2}` (a 5 N push on the key, let go, state + screen colour toggle and come back, history "
    "reading, reset, a close-up render of the screen); then `./ctl check --steps 100 --object <the key> --object <its "
    "panel>` (one --object flag per name) must PASS rest and finite_after, and penetration must show no overlap that "
    "involves the key, its cap or anything you added. Penetration is scene-wide: an overlap that was already in the "
    "delivered scene between other things (the delivered scene passed Isaac) is not yours to fix in this pass -- name "
    "it in REPORT.md and finish; do not stop to ask for a scope exception (nobody can answer during the session). An Isaac latch test (the key pushed in Isaac, twice) runs after you "
    "finish: a key that does not return or a press that does not register fails the delivery.\n"
    "{n3}. REPORT.md: add '## Retrofit' (the latch: name, key, press/release if a joint, screen, looks, the check, the "
    "self-test result). If REPORT.md has a section '## Known limitation: printer screen and electronics (added "
    "2026-11-06)', replace that whole section (heading and text) with '## Printer screen and electronics (latch "
    "retrofit, 2026-11-06)' saying what is now simulated (the awake/asleep state, which key toggles it, the screen's "
    "look per state, the task check) and what still is not (the screen's menus/content).\n"
    "Renaming the button in step 1 is allowed in this pass (an exception to 'no renaming'); it keeps the task's check "
    "name on the latch.")


def hint(sid, sc, task):
    k = cat(sid)
    bts = buttons(sc)
    if sid in SPECIAL:
        return COMMON_HEAD.format(now=SPECIAL[sid][0]) + SPECIAL[sid][1] + COMMON_TAIL.format(n=2, n1=3, n2=4, n3=5, key2=""), "z"
    if k == "a":
        lb = [b for b in bts if "latch=True" in b[2].replace(" ", "")] or bts
        name, cap, call = lb[0]
        ch = checks_on(task, {name})
        now = f"has the key as a latching button: `{call}`"
        if len(lb) > 1 or "for " in sc[max(0, sc.find(call[:20]) - 80):sc.find(call[:20])]:
            now += f" (made in a loop: {len(lb)} latching buttons; only the printer's sleep/wake/energy-saver key is the latch's key)"
        kn = f"{name}_key" if f"'{name}_key'" not in sc and f'"{name}_key"' not in sc else f"{name}_button"
        step = (f"1. Make that key momentary and rename it: rss.button('{kn}', '{cap}', ...same on/travel/press_force, "
                f"no latch, no states, no state), and add rss.latch('{name}', button='{kn}', screen=<the display>, "
                f"looks=...) so the task's check keeps the name '{name}'. "
                + (f"The current check on it: {json.dumps(ch)}." if ch else f"task.json has no check on '{name}' yet: add one (step 2).")
                + " If the key in the clip is not this cap, say so in REPORT.md and still use this cap.\n")
        key2 = ""
    elif k == "b":
        now = "has a separate wake key and sleep key: " + "; ".join(f"`{b[2]}`" for b in bts)
        ch = checks_on(task, {b[0] for b in bts})
        step = ("1. Make both keys momentary buttons (drop latch=True, states=, state=; keep their names, caps, on, travel, "
                "press_force) and add ONE rss.latch('printer_power', sets={'<wake button>': 'awake', '<sleep button>': "
                "'asleep'}, screen=<the display>, looks=...) -- list first the key that LEAVES the latch's initial state. "
                "If one key is a power key that the task does not press, leave it as it is and use only the wake/sleep "
                "keys the task presses (a single key that toggles: button= instead of sets=). Replace the old checks on "
                f"these buttons ({json.dumps(ch)}) by the latch's check (step 2); the buttons need no check of their own.\n")
        key2 = " key2=<the body label of the second key's cap (the one that returns to the initial state)>"
    elif k == "c":
        j = C[short(sid)]
        now = ("has the key as its articulated asset's own joint" + (f" ('{j}')" if j else "")
               + " with no return spring; a joint_position check (if any) is all that scores it")
        step = (f"1. Add rss.latch('printer_power', joint='{j or '<asset>/<key joint>'}', press=<q>, release=<q/2>, "
                "screen=<the display>, looks=...). press is about 60% of the key's travel (m for a slide, rad for a "
                "hinge), SIGNED the way the key moves when pushed in: add the latch with a guess, then run "
                "`OUT=$PWD/run/latch_test /home/rss/latch1/robosimstudio/.venv/bin/python /home/rss/latch1/tools/"
                "latch_scene_test.py $PWD printer_power probe` (a 5 N push into the key along minus its body's z; give "
                "push=fx,fy,fz in world N or at=x,y,z in the key body's frame if that is not 'in') and take the sign of "
                "q_pushed. Give that joint a return spring: its rss.JointSpec target_ke > 0 at q=0 (and a small "
                "target_kd), strong enough that the key comes back past release within 0.5 s but a 5 N push still "
                "passes press. A joint_position check that only stood in for the press may be replaced by the latch's "
                "check; keep any other check. If the task's key is not an asset joint after all (or there are two "
                "joints, a wake and a sleep key), use the joint the task presses for a toggling latch.\n")
        key2 = ""
    else:
        now = "has no key at all for the sleep/wake (energy-saver) step"
        step = ("1. Add the key first: a small key cap (rss.box or rss.cylinder, about 5 g, its colour from the clip) on "
                "the printer's control panel where the clip shows the sleep / energy-saver key, a free body resting in "
                "place, touching the panel, not overlapping, and rss.button('sleep_key_button', '<cap name>', "
                "on='<the panel entity or body>', travel=.003, press_force=3.5) (momentary). Then rss.latch("
                "'printer_power', button='sleep_key_button', screen=<the display>, looks=...). If the scene has no "
                "printer display at all, add a thin static slab for it on the panel where the clip shows it, built dark "
                "if dark in the first frame. Name the cap and its place in REPORT.md.\n")
        key2 = ""
    return COMMON_HEAD.format(now=now) + step + COMMON_TAIL.format(n=2, n1=3, n2=4, n3=5, key2=key2), k


out = []
for r in rows:
    sid = r["scene_id"]
    d = scenes / sid
    h, k = hint(sid, (d / "scene.py").read_text(), json.loads((d / "task.json").read_text()))
    out.append({"scene_id": sid, "instruction": r["task"], "mechanisms_hint": h, "expect": "screen", "_cat": k})
order = {"a": 0, "b": 1, "c": 2, "d": 3, "z": 4}
out.sort(key=lambda x: (x["scene_id"] not in FIRST, order[x["_cat"]], x["scene_id"]))
with open(outp, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["scene_id", "instruction", "mechanisms_hint", "expect"])
    w.writeheader()
    for x in out:
        w.writerow({k: v for k, v in x.items() if k != "_cat"})
with open(outp + ".order.txt", "w") as f:
    for i, x in enumerate(out, 1):
        f.write(f"{i:2d} {x['_cat']} {x['scene_id']}\n")
print(len(out), {c: sum(1 for x in out if x["_cat"] == c) for c in "abcdz"})
