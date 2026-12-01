"""Insert the Fidelity section (2026-11-07, user-approved) into runner/prompt.md and runner/prompt_mechanisms.md.

Targeted insertion into the CURRENT files (another agent may be editing them): re-read, back up once to
<f>.bak_fidelity1107, insert at anchors, check prompt.md's str.format fields are unchanged, write <f>.new, mv.
Idempotent: a file that already has the section is left alone.

    python3 patch_prompt_fidelity.py <runner dir> [--dry]
"""
import os
import shutil
import string
import sys
from pathlib import Path

MARK = "## Fidelity: match the video while you build"

SECTION = """## Fidelity: match the video while you build (rule of 2026-11-07)

Physics and fidelity are one job, done together from the first object, not one after the other. The hour is for
both: a scene that passes the checks with simplified stand-ins is not finished.
- **Build each thing faithfully from the start.** Every object visible in the video is in the scene, with the right
  count, size, shape, arrangement and colour/texture: crumpled, bunched, folded, rolled or heaped where the video
  shows it (a crumpled tissue is a wadded, irregular lump; a bunched towel is bunched; a heap of tags is a heap of
  about that many tags) -- never a flat sheet, a single block or a few scattered pieces standing in for it. Hard
  things stay rigid; soft things are the soft kind they really are.
- **Never pass physics on a simplified stand-in and plan to add the detail later.** Shape, count and packing change
  how things settle: detail added later breaks the checks the stand-in passed. As you add or change each object, run
  `./ctl check --steps 100 --object <it and its neighbours>` (penetration, rest and finite_after must PASS) and a
  render-and-compare (`./ctl compare ...`), then go on to the next one.
- **At least 4 render-and-compare rounds** over the session (each `./ctl compare` leaves run/cmp_NNN_beside.png).
  Look at every picture object by object: what is missing, the wrong count, size or shape, misplaced, the wrong
  colour. Fix the biggest difference, re-check the physics of what you changed, compare again.
- **FIDELITY.md** in this folder: write it with your first task.json and update it after every compare round. One
  table row for every object seen in the video:

  | object | scene.py names | present | count (video / scene) | shape matched | colour matched | notes |
  |---|---|---|---|---|---|---|
  | crumpled tissue | tissue_0 | Y | 1 / 1 | Y | Y | wadded lump, about 6 cm across |
  | heap of hang tags | tag_00 ... tag_39 | Y | ~40 / 40 | N | Y | heap too flat: 2 layers, video shows ~5 |

  `present`, `shape matched` and `colour matched` are Y or N (an N says why in notes). `scene.py names` lists the
  scene's entities that make up the object (all of them, or a first ... last range); when the brief gives an object
  list, use its object names in the `object` column. Under the table, a `## Known differences` heading with a short
  list of what still differs from the video and why.
- **Tiled renderer (machines C and E):** every soft body -- cloth, paper, bags, soft bodies, particle ropes -- renders
  plain white there whatever its material, so white in the render is not a missing colour. Check a soft body's colour
  and texture in scene.py (the material you set) and its shape by geometry (its vertex extents, its silhouette in the
  comparison). Never swap it for a rigid stand-in to get colour.
- **When to stop.** Stop early only when the checks pass, you have done at least 4 compare rounds, and FIDELITY.md
  shows every object present with shape and colour matched. Otherwise keep improving fidelity, re-checking physics
  for each change, until about 10 minutes before the deadline, then finalise REPORT.md, task.json and FIDELITY.md.
  The runner checks this: a session that stops early with fewer than 4 compare rounds, without FIDELITY.md, or with
  unmatched rows is sent back to carry on.
- When a faithful object will not pass the physics checks, fix the physics (spacing, contact settings, mesh, support),
  not the object; if it still fails, say so in REPORT.md and leave the decision to the gates and the repair session.

"""

MECH_NOTE = ("(In a build session all of this applies. In a retrofit or repair session, apply it to the parts you add "
             "or change: build them as the video shows them, compare them, and keep FIDELITY.md rows for them.)\n\n")

OLD_END = "When the scene is done and the three files are written, stop: finishing early is fine."
NEW_END = ("When the scene is done -- the checks pass, at least 4 compare rounds are done and FIDELITY.md shows every\n"
           "object matched -- and REPORT.md, task.json and FIDELITY.md are written, stop: finishing early is fine then.")
OLD_DELIV = "- `REPORT.md` under its four headings"
NEW_DELIV = ("- `FIDELITY.md`: the object table and the known differences (see *Fidelity* above).\n"
             "- `REPORT.md` under its four headings")


def fields(text: str) -> set:
    return {f for _, f, _, _ in string.Formatter().parse(text) if f is not None}


def patch(path: Path, kind: str, dry: bool) -> str:
    text = path.read_text()
    if MARK in text:
        return f"{path.name}: already has the section, unchanged"
    if kind == "prompt":
        anchor = "## The Isaac check, during the build"
        assert text.count(anchor) == 1, f"{path.name}: anchor {anchor!r} x{text.count(anchor)}"
        body = SECTION.replace("{", "{{").replace("}", "}}")  # prompt.md goes through str.format
        new = text.replace(anchor, body + anchor, 1)
        assert new.count(OLD_END) == 1 and new.count(OLD_DELIV) == 1, f"{path.name}: end/deliverables anchors"
        new = new.replace(OLD_END, NEW_END, 1).replace(OLD_DELIV, NEW_DELIV, 1)
        before, after = fields(text), fields(new)
        assert before == after, f"format fields changed: {before ^ after}"
        new.format(**dict({f: "x" for f in after if f and not f[0].isdigit()}, duration_s=1.0))  # renders
    else:
        anchor = "## Retrofit repair prompt"
        assert text.count(anchor) == 1, f"{path.name}: anchor x{text.count(anchor)}"
        # the rules part (before the anchor) is not str.format'ed; the retrofit part after it is (left untouched)
        body = SECTION.replace("\n\n", "\n\n" + MECH_NOTE, 1)
        new = text.replace(anchor, body + anchor, 1)
        retro_b, retro_a = text.split(anchor, 1)[1], new.split(anchor, 1)[1]
        assert retro_b == retro_a
    if dry:
        return f"{path.name}: would insert {len(new) - len(text)} chars"
    bak = path.with_name(path.name + ".bak_fidelity1107")
    if not bak.exists():
        shutil.copy2(path, bak)
    if path.read_text() != text:
        raise SystemExit(f"{path.name} changed while patching; re-run")
    tmp = path.with_name(path.name + ".new")
    tmp.write_text(new)
    shutil.copymode(path, tmp)
    os.replace(tmp, path)
    return f"{path.name}: inserted {len(new) - len(text)} chars (backup {bak.name})"


if __name__ == "__main__":
    d = Path(sys.argv[1])
    dry = "--dry" in sys.argv
    print(patch(d / "prompt.md", "prompt", dry))
    print(patch(d / "prompt_mechanisms.md", "mech", dry))
