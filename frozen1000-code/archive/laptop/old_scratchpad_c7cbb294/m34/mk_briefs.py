"""Build per-scene rebuild briefs (previous_attempts.md text + job fields) for the missing-34 rebuilds -> briefs.json.
Light: reads the downloaded task_definition.json files only."""
import csv, glob, json, re
from pathlib import Path

M = Path(__file__).resolve().parent
SRC = json.load(open(M / 'srcs.json'))
STATE = [r for r in csv.DictReader(open('/home/test/Desktop/frozen1000_STATE.csv')) if r['state'] == 'MISSING (find/rebuild)']

SEAT_RULE = open(__import__("pathlib").Path(__file__).resolve().parent / "seat_rule.txt").read()

PLUG_IN = """MECHANISM REQUIRED (user rule 2026-11-12: model EVERY mechanism the task needs; no voter-only or dropped checks):
- The adapter/charger plugging into its socket is a real mechanism: `rss.plug(name, plug=<adapter body>, socket=<outlet or strip body>, break_force=<N>, insert_axis=<out-of-port direction in the socket frame>)`, built UNPLUGGED where the adapter starts (`state="unplugged"`, `mated=` its seated pose in the socket's frame, read from the clip: the socket the person uses).
- Any other adapters already plugged into the strip/outlet are their own `rss.plug` in state "plugged" (they must stay plugged).
- task.json success MUST contain `{"measure": "mechanism_state", "args": {"a": "<plug name>"}, "op": "==", "value": "plugged"}` for the target plug (and "plugged" checks for the adapters that must stay in), plus checks for the rest of the original success conditions below (e.g. adapter no longer on the floor/desk, robot released it: hands_clear). Thresholds may be tuned slightly; no condition may be dropped or turned into a comment.
- The goal state (adapter seated in the socket at `mated`) must be stable in Isaac: the exporter turns rss.plug into a breakable joint; make sure the seated pose does not interpenetrate the socket body."""

UNPLUG = PLUG_IN.replace('built UNPLUGGED where the adapter starts (`state="unplugged"`, `mated=` its seated pose in the socket\'s frame, read from the clip: the socket the person uses)',
                         'built PLUGGED where the adapter starts in the clip (seated in its socket)').replace(
    '"value": "plugged"} for the target plug', '"value": "unplugged"} for the target plug')

BAND = """MECHANISM REQUIRED (user rule 2026-11-12: model EVERY mechanism the task needs; no voter-only or dropped checks):
- An earlier build was withdrawn because "elastic band stretched around a bundle" was not modelled. Here it must be: the rubber band is a CLOSED elastic `rss.rod` loop (a band, real stretch stiffness), free on the surface where it starts; tags are thin rigid or sheet bodies as the clip shows; nothing pinned/kinematic.
- The bound state must be physically real: a band stretched around the stack holds the tags together. Show it in the page once (band placed around the stack in a goal pose, it stays wrapped and the stack holds), then reset.
- task.json success MUST check the binding with measured checks, not text: e.g. the band encircles the stack (the stack's tags `containment` inside a region framed by the band, or `distance` from the band's centre to the stack's centre below the stack's half-width with the band ring horizontal-around the stack), the tags stacked (containment in the stack region), and the bundle placed as the task says. If a measure cannot express "band around the stack", say so plainly in REPORT.md under "MECHANISM NOT MODELLED" -- never fake it."""

BAG = """MECHANISM REQUIRED (user rule 2026-11-12: model EVERY mechanism the task needs; no voter-only or dropped checks):
- The ziplock bag is an `rss.bag(...)` (real film) with its zip as `rss.seal(name, bag, break_force=<N per point>, points=3, state="open")` -- open as in the clip.
- task.json success MUST include `mechanism_state` == "closed" for that seal, `containment` of every listed item inside the bag, and the bag inside the destination bin (all original conditions below)."""

SNAP = """MECHANISM REQUIRED (user rule 2026-11-12: model EVERY mechanism the task needs; no voter-only or dropped checks):
- Each tag pin + cap pair is joined by `rss.snap(name, a=<cap>, b=<pin>, break_force=<N>)`, built SEPARATE as in the clip (`state="separate"`, `mated=` the cap's snapped pose in the pin's frame).
- task.json success MUST include `mechanism_state` == "snapped" for each of the six pairs plus `containment` of every pin and cap in the collection box."""

STAMP = """MECHANISM REQUIRED (user rule 2026-11-12: model EVERY mechanism the task needs; no voter-only or dropped checks):
- The self-inking stamp has a spring plunger: model it as a device with `rss.button(name, <plunger body>, travel=<m>, press_force=<N>, on=<stamp frame>)` (pressed/released).
- "card_1 and card_2 are marked by stamp_1" must be checkable from the simulation, not a voter. Use what the library has (e.g. a mechanism_state with a `sequence`, or a stick/latch that records a press made on each card). If the library cannot represent an ink impression made on a specific card, write that plainly in REPORT.md under "MECHANISM NOT MODELLED" -- never fake it -- and still build everything else."""


PLUG_IN = PLUG_IN + '\n' + SEAT_RULE
UNPLUG = UNPLUG + '\n' + SEAT_RULE
SNAP = SNAP + '\n' + SEAT_RULE


def kind(td):
    preds = {g.get('predicate') for g in td.get('original_goals', [])}
    if preds & {'plugged_into', 'inserted_into', 'attached_to'}:
        return 'plug', PLUG_IN
    if 'unplugged_from' in preds:
        return 'unplug', UNPLUG
    if 'wrapped_around' in preds:
        return 'band', BAND
    if 'stamped_with' in preds:
        return 'stamp', STAMP
    if 'attached' in preds:
        return 'snap', SNAP
    if 'sealed' in preds or 'ziplock' in td.get('task', ''):
        return 'bag', BAG
    return 'other', ''


def objects(td):
    out = []
    for k, v in (td.get('native_object_bindings') or {}).items():
        if not v:
            continue
        out.append(f"- {k}: {v.get('source_description') or ''} ({v.get('manifest_role') or '-'}, "
                   f"{v.get('source_physics_type') or '-'}{', static' if v.get('dynamic') is False else ''})")
    s = "\n".join(out)
    return s[:2200]


def brief(fid, td, kname, mech, window_note):
    fin = "\n".join(f"- {x}" for x in td.get('original_final_success_conditions') or [])
    fail = "\n".join(f"- {x}" for x in (td.get('original_failure_conditions') or [])[:6])
    stages = "\n".join(f"- {s.get('action')} ({s.get('source_evidence', '')[:160]})" for s in td.get('original_stages') or [])
    return f"""PREVIOUS ATTEMPTS (benchmark rebuild, user-approved 2026-11-12). This clip is benchmark scene {fid}. It was built
before by the older EgoInfinity packager; that package does not model the mechanism its task operates, so the task could
not be tested in simulation. You build it fresh as an RSS twin. The scene ID stays the same: this is the SAME task.

THE TASK (keep it exactly; task.json "instruction" must be this sentence, unchanged):
{td.get('task')}

Original success conditions (ALL must be in task.json as measured checks; only trivial threshold tweaks allowed):
{fin}

Original failure conditions:
{fail}

What the person does (original stages):
{stages}

{mech}

Objects in the original task definition (build each as it really is; you may add what the clip shows):
{objects(td)}
{window_note}"""[:6000]


def main():
    out = {}
    for r in STATE:
        fid = r['frozen_id'] if 'frozen_id' in r else r['scene_id'].split('__')[-1]
        bare = r['scene_id'].split('__')[-1]
        f = glob.glob(str(M / f'td/*__{bare}.json'))
        if not f:
            continue  # the RSS scene: handled separately
        td = json.load(open(f[0]))
        kname, mech = kind(td)
        out[bare] = {'frozen_scene_id': r['scene_id'], 'pkg': Path(f[0]).stem, 'kind': kname,
                     'task': td.get('task'), 'source': SRC.get(bare, {}).get('src') or '',
                     'brief_core': brief(bare, td, kname, mech, '{WINDOW_NOTE}')}
    # the RSS scene (twin job): same band rule, its own task
    out['347354e9644a4dc1b9c3da23c5a4ba88'] = {
        'frozen_scene_id': 'egoinfinity__347354e9644a4dc1b9c3da23c5a4ba88', 'pkg': None, 'kind': 'band',
        'task': "Gather the eight selected loose hangtags onto the partial stack, bind it with the yellow rubber band, and place the bundle beside the existing bundles on the right side of the red mat.",
        'source': SRC['347354e9644a4dc1b9c3da23c5a4ba88']['src'],
        'brief_core': f"""PREVIOUS ATTEMPTS (benchmark rebuild, user-approved 2026-11-12). This clip is benchmark scene
egoinfinity__347354e9644a4dc1b9c3da23c5a4ba88. Its earlier RSS twin was dropped: it failed the Isaac check (a soft loose
tag moved 425 mm in the 1.5 s rest check; the re-export with the current library failed Isaac), and the band binding was
not modelled. You build it fresh. The scene ID stays the same: this is the SAME task.

THE TASK (keep it exactly; task.json "instruction" must be this sentence, unchanged):
Gather the eight selected loose hangtags onto the partial stack, bind it with the yellow rubber band, and place the bundle beside the existing bundles on the right side of the red mat.

{BAND}

Rest check lesson: every soft tag must lie flat and settled at the start (not hovering, not interpenetrating); run the
Isaac try script before you finish.
{{WINDOW_NOTE}}"""}
    json.dump(out, open(M / 'briefs.json', 'w'), indent=1, ensure_ascii=False)
    from collections import Counter
    print(len(out), Counter(v['kind'] for v in out.values()))


if __name__ == '__main__':
    main()
