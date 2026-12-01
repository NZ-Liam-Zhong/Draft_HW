from pathlib import Path
s = (Path.home() / "rss/dq_fixed.py").read_text()
reps = [
    ('name = f"{sid}__fixed__{a.level}"', 'name = f"{sid}__fixed_hold__{a.level}"'),
    ('("doab_fixed_" + a.level)', '("doab_fixedhold_" + a.level)'),
    ('dest = f"{BUCKET}/from_gcp/doability_{a.level}/{sid}__fixed" if',
     'dest = f"{BUCKET}/from_gcp/doability_{a.level}/{sid}__fixed_hold" if'),
    ('(logs / "prompt_doability.txt").write_text(prompt)',
     'prompt = prompt.replace("~/rss/isaac_doab/", "~/rss/isaac_doab_plan/") + HOLD_NOTE; '
     '(logs / "prompt_doability.txt").write_text(prompt)'),
]
for a, b in reps:
    assert s.count(a) == 1, a
    s = s.replace(a, b)
NOTE = ('HOLD_NOTE = ("\\n\\nGRIP (fix VM rerun, 2026-11-12): this toolkit has the hold grip. For tiny or light parts '
        '(gram-scale strips, charms, cards) run level2.py with `--grip-mode hold` (or close(mode=\\"hold\\") in the routine): '
        'the fingers stop and hold at first pad contact instead of squeezing to the force limit, so a light part is not '
        'pushed out of the jaws. See level2/README.md.\\n")\n')
s = s.replace('BUCKET = "gs://rss-frozen1000-sync"\n', 'BUCKET = "gs://rss-frozen1000-sync"\n' + NOTE, 1)
(Path.home() / "rss/dq_fixed_hold.py").write_text(s)
import ast
ast.parse(s)
print("ok")
