"""Content check for a retrofit before delivery.
v1 (2026-11-04): reject unless the change adds the mechanism kind triage expected (Gemini Pro 'passed' adding no plug;
Flash/Pro commented out stickers).
v2 (2026-11-05, user-approved): the expected kind is a hint, not a rule. Agents often add a different, sensible
mechanism or correctly decline one the library cannot model.
  OK      adds >= 1 mechanism, every added mechanism has a mechanism_state check, nothing commented out, and the
          expected kind is there (or waived by hand review in guard_waivers.txt)
  REVIEW  the same, but the expected kind is missing; or no change at all (a no-change the agent explains):
          kept as retrofit_failed/ for hand review (deliver_review.sh delivers an approved one)
  REJECT  a mechanism without its check, a commented-out mechanism, or a change that adds no mechanism
Exit 0 only for OK.
Usage: retrofit_guard.py <status.json> <retrofit.diff> [<retrofitted task.json>]"""
import json, os, re, sys

status, diff = sys.argv[1], sys.argv[2]
j = json.load(open(status)); expect = ((j.get("retrofit") or {}).get("expect") or "").strip()
KINDS = ("snap", "join", "screw", "seal", "stick", "plug", "button", "switch", "latch")
sec, added = None, {"scene": [], "task": []}
for l in open(diff, errors="replace").read().splitlines():
    if l.startswith("+++ "):
        sec = "task" if l.split()[1].endswith("task.json") else "scene"
    elif l.startswith("+") and sec:
        added[sec].append(l[1:])
scene_add = "\n".join(x for x in added["scene"] if not x.lstrip().startswith("#"))
task_add = "\n".join(added["task"])
mechs = re.findall(r"rss\.(" + "|".join(KINDS) + r")\(\s*(?:name\s*=\s*)?f?['\"]([^'\"]+)['\"]", scene_add)
# a mechanism named through a variable (rss.screw(name=jname, ...)) is added too (019fef5a, 2026-11-06)
var_mechs = re.findall(r"rss\.(" + "|".join(KINDS) + r")\(\s*(?:name\s*=\s*)?([A-Za-z_]\w*)\s*[,)]", scene_add)
kinds_added = {k for k, _ in mechs} | {k for k, _ in var_mechs}
waived = set()
try:
    for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "guard_waivers.txt")):
        f = l.split("#")[0].split()
        if len(f) == 2 and f[0] == j.get("scene_id"): waived.add(f[1])
except FileNotFoundError:
    pass
need = {"adhesive": ("stick",), "device": ("button", "switch"), "screen": ("latch",)}
exp = [k for k in re.split(r"[+ ,/]", expect) if k in KINDS + ("adhesive", "device", "screen")]

reject, review = [], []
if any(re.search(r"^\s*#.*rss\.(" + "|".join(KINDS) + r")\(", l) for l in added["scene"]):
    reject.append("a mechanism was commented out")
n_checks = task_add.count('"mechanism_state"')
# optional 3rd arg, the retrofitted task.json (latch lane 2026-11-06): a check edited in place (a latching button's
# check kept under the latch's name, only its args changed) shows no added '"mechanism_state"' line in the diff
final_names = set()
if len(sys.argv) > 3:
    def _walk(x):
        if isinstance(x, dict):
            if x.get("measure") == "mechanism_state" and isinstance(x.get("args"), dict) and x["args"].get("a"):
                final_names.add(str(x["args"]["a"]))
            for v in x.values(): _walk(v)
        elif isinstance(x, list):
            for v in x: _walk(v)
    try: _walk(json.load(open(sys.argv[3])))
    except (OSError, ValueError): pass
    n_checks += sum(1 for _, n in mechs if n in final_names)
if not (j.get("changed_lines") or 0):
    review.append("no change (agent's explanation to review)")
elif not mechs and not var_mechs and '"joint_position"' in task_add and not scene_add.strip():
    # targeted pass (2026-11-06): the control is already a joint of its asset; the fix is a task check on that joint
    review.append("task check on an existing asset joint (joint_position), no scene change: confirm the joint is the control")
elif not mechs and not var_mechs:
    reject.append("changed the scene but added no mechanism")
else:
    if n_checks == 0:
        reject.append("no mechanism_state check added to task.json")
    else:
        # a button that is a latch's key (rss.latch(..., button="k") or sets={"k": ...}) is checked through the latch
        keys = set(re.findall(r"\bbutton\s*=\s*['\"]([^'\"]+)['\"]", scene_add))
        for sm in re.finditer(r"\bsets\s*=\s*\{([^}]*)\}", scene_add):
            keys |= set(re.findall(r"['\"]([^'\"]+)['\"]\s*:", sm.group(1)))
        literal = [n for k, n in mechs if "{" not in n and not (k == "button" and n in keys)]
        missing = [n for n in literal if f'"{n}"' not in task_add and n not in final_names]
        templated = [n for _, n in mechs if "{" in n]
        if missing and not templated:
            reject.append("no mechanism_state check for " + ", ".join(missing))
    for k in exp:
        if k in waived: continue
        if not set(need.get(k, (k,))) & kinds_added:
            review.append(f"expected {'/'.join(need.get(k, (k,)))} not added (added: {', '.join(sorted(kinds_added))})")
# rss.screw has no mated pose (seat = as-built pose): a screw built "loose" that the task must seat/thread is only right
# if it was built resting in its own hole -- hand review (2026-11-05)
loose = []
for mm in re.finditer(r"rss\.screw\(\s*(?:name\s*=\s*)?f?['\"]([^'\"]+)['\"]", scene_add):
    depth, i = 0, mm.start() + len("rss.screw")
    while i < len(scene_add):
        ch = scene_add[i]; depth += (ch == "(") - (ch == ")"); i += 1
        if depth == 0: break
    call = scene_add[mm.start():i]
    if re.search(r"state\s*=\s*['\"]loose['\"]", call) and not re.search(r"\bmated\s*=", call): loose.append(mm.group(1))
for mm in re.finditer(r"rss\.screw\(\s*(?:name\s*=\s*)?f?['\"]([^'\"]+)['\"]", scene_add):
    depth, i = 0, mm.start() + len("rss.screw")
    while i < len(scene_add):
        ch = scene_add[i]; depth += (ch == "(") - (ch == ")"); i += 1
        if depth == 0: break
    if re.search(r"\bmated\s*=", scene_add[mm.start():i]):
        review.append(f"screw {mm.group(1)} has a mated seat: check the seat pose by hand (Isaac does not test engagement)")
# snaps, joins and plugs with a seat pose need the same hand check (c03acad4, 2026-11-06)
for mm in re.finditer(r"rss\.(snap|join|plug)\(\s*(?:name\s*=\s*)?f?['\"]?([^'\",)]+)", scene_add):
    depth, i = 0, mm.start() + len("rss.") + len(mm.group(1))
    while i < len(scene_add):
        ch = scene_add[i]; depth += (ch == "(") - (ch == ")"); i += 1
        if depth == 0: break
    if re.search(r"\bmated\s*=", scene_add[mm.start():i]):
        review.append(f"{mm.group(1)} {mm.group(2)} has a mated seat: check the seat pose by hand (Isaac does not test engagement)")
for n in loose:
    k = task_add.find(f'"{n}"')
    if k >= 0 and re.search(r'"value":\s*"(seated|threaded)"', task_add[k:k + 300]):
        review.append(f"screw {n} starts loose and must end seated/threaded: only valid if built resting in its hole (no mated= given)")
if reject:
    print("REJECT: " + "; ".join(reject)); sys.exit(1)
if review:
    print("REVIEW: " + "; ".join(review)); sys.exit(2)
print("OK"); sys.exit(0)
