"""Previous-attempts brief for fresh builds (user-approved 2026-11-06): a fresh build used to start blind (only repairs
were told what failed). Now a fresh retry gets the last Isaac failure report, the gate's reason and the earlier agent's
REPORT.md; a cross-machine rebuild gets sources/<scene>/previous_attempts.md. Both get the standing lessons. The brief
heads the prompt and is kept in the twin as PREVIOUS_ATTEMPTS.md. First builds are unchanged."""
import sys, shutil
p = sys.argv[1]; t = open(p).read(); shutil.copy(p, p + ".bak_prevbrief")
a = '''    if mode in ("build", "fresh"):
        if mode == "fresh":
            ctl_json(twin, ["quit"], env, timeout=60)
            kill_pages(twin)
        shutil.rmtree(twin, ignore_errors=True)
        src = SOURCES / job["scene_id"]'''
assert t.count(a) == 1
t = t.replace(a, '''    brief = ""
    if mode in ("build", "fresh"):
        src = SOURCES / job["scene_id"]
        brief = previous_brief(mode, twin, result, failure, src)
        if mode == "fresh":
            ctl_json(twin, ["quit"], env, timeout=60)
            kill_pages(twin)
        shutil.rmtree(twin, ignore_errors=True)''')
b = '''        (twin / "job.json").write_text(json.dumps(job, indent=2, ensure_ascii=False))
'''
assert t.count(b) == 1
t = t.replace(b, b + '''        if brief:
            (twin / "PREVIOUS_ATTEMPTS.md").write_text(brief)
''')
c = '''    (logs / f"prompt_{mode}.txt").write_text(prompt)
'''
assert t.count(c) == 1
t = t.replace(c, '''    if brief:
        prompt = brief + "\\n\\n" + prompt
        rec["previous_brief_chars"] = len(brief)
''' + c)
d = '''def save_attempt(name: str, k: int, result: Path) -> Path:'''
assert t.count(d) == 1
t = t.replace(d, '''LESSONS = """Lessons from scenes that failed the gates before (apply them while building, not after):
- Isaac needs about 1 mm between touching soft pieces. The construction settle re-packs soft layers to the solver's own
  contact distance, so spacing goes in the contact settings (VBD particle_self_contact_radius ~1.1 mm, margin ~1.5x,
  layer pitch to match), not only in authored positions.
- Soft meshes made of long sliver triangles or very fine triangles (edges under ~1 mm) get crushed and thrown: use
  coarse, evenly shaped meshes (edges of ~1.5 mm or more).
- Rigid parts end up slightly inside cloth after the settle and are pushed out in Isaac; a shape that can roll then
  rolls away. Model the part as it really is (a bolt with its head, a flat-sided part) so it rests stably.
- Stacks and bundles authored too close interleave: give them real clearance. Nothing may start inside another thing.
- A part balanced on an edge or a point tips over: rest it the way the clip shows it resting.
- Never fix motion by making a free thing static, fixed or kinematic, or by deleting it.
- Run ./ctl check and the Isaac check (isaac_try_c.sh) on each group of things as you place it, not only at the end."""


def previous_brief(mode: str, twin: Path, result: Path, failure: dict | None, src: Path) -> str:
    """The brief for a fresh build of a clip that was built before and failed (2026-11-06)."""
    parts = []
    if mode == "fresh":
        why = (failure or {}).get("why", "")
        try:
            rep = retry.failure_report(result / "isaac")
        except Exception as exc:  # noqa: BLE001
            rep = f"(no report: {exc})"
        old = ""
        try:
            old = (twin / "REPORT.md").read_text(errors="replace")[:3000]
        except OSError:
            pass
        parts.append("PREVIOUS ATTEMPT IN THIS JOB. This clip was just built and the result failed the delivery gates"
                     f" ({why}). You start a fresh scene, but do not repeat what went wrong.\\n\\nWhat failed in Isaac:\\n"
                     + rep + ("\\n\\nWhat the earlier agent reported (its own REPORT.md):\\n" + old if old else ""))
    else:
        f = src / "previous_attempts.md"
        if f.exists():
            parts.append(f.read_text(errors="replace")[:6000])
    if not parts:
        return ""
    return "\\n\\n".join(parts) + "\\n\\n" + LESSONS + "\\n\\n(This brief is also in PREVIOUS_ATTEMPTS.md in your folder.)"


''' + d)
open(p, "w").write(t)
print("patched")
