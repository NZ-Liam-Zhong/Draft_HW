#!/usr/bin/env python3
"""lessons_digest.py -- the daily "learning from failures" digest for the operator.

Reads the scenes delivered to the NAS in the last N hours (status.json with its retry-ladder attempts and
verdicts, isaac/isaac_check.json, isaac/grain_check.json, isaac/manifest.json) and the hand-fix notes written in the
same window (HANDFIX.md, isaac/SOFTFIX.md, SOFT_MOTION_NOTE.md, CLOTH_NOTE.md, plus an optional operator notes file),
and prints a short digest:

  * gate-failure categories with counts and example scenes, grouped by the runner's failure_category (status.json
    verdict / attempts[].verdict, from 2026-11-06), else classified from the reports as before (final failures,
    and failures the retry ladder or a hand fix later repaired -- a failure that was repaired is still a lesson);
  * which categories lint_scene.py already covers (and, where a twin carries a lint.json, whether the linter flagged
    the failing scene before delivery);
  * suggested new lint rules / prompt lessons for the categories it does not cover;
  * the hand-fix notes of the window, each tagged with the lesson it matches.

Read-only. Never walks the NAS recursively: one listing of the scene root, then specific files.

    python lessons_digest.py --hours 24 [--root /mnt/nas/Finished_Scenes/rss] [--notes hand_fix.txt]
                             [--out digest.md] [--json digest.json]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from collections import defaultdict
from pathlib import Path

ROOT = "/mnt/nas/Finished_Scenes/rss"

# category -> (what it means, lint rules that cover it (empty: not covered), suggestion when not covered)
CATS = {
    "soft_moved": ("soft pieces thrown / fell / moved > 100 mm at rest in Isaac",
                   ["soft_gap", "soft_contact_small", "soft_contact_large", "soft_mesh"], ""),
    "soft_nonfinite": ("a soft piece went non-finite in Isaac", ["soft_mesh"], ""),
    "soft_not_simulated": ("a soft piece never moved in Isaac (flagged 'not simulated')", [],
                           "lint rule: a thin soft piece lying exactly at Isaac's 0.5 mm rest offset above a rigid surface "
                           "(019ff5ed's tape label at z=0.5 mm): flag gap in [0.4, 0.6] mm and suggest ~1.2 mm"),
    "rigid_drift": ("rigid bodies drifted past the rest bar (30 mm .. 1 m)",
                    ["tip_edge", "floating", "rigid_overlap", "roll_on_soft", "rigid_in_soft"], ""),
    "rigid_flung": ("a body moved >= 1 m or was thrown out in RoboSimStudio's settle",
                    ["rigid_overlap", "floating"], ""),
    "group_settle": ("a pile/row settling as a group (many bodies near the bar)", ["tip_edge"],
                     "prompt lesson: settle piles and rows as a whole; lint could add a 'many bodies on one soft or "
                     "inclined support' rule"),
    "pose_error": ("a body did not start where the scene put it (start pose error > 5 mm)", [],
                   "usually an exporter/articulation issue: send to the exporter backlog, not the build agent"),
    "mechanism": ("a mechanism moved apart / broke at rest, or failed its static check", ["screw_seat"],
                  "lint rule: port isaac_check.mechanism_static_checks (break_force >= max(5x held weight, 2 N), "
                  "only the initial state enabled) and check the mated pose for overlaps"),
    "mechanism_screw": ("a screw came apart from its host at rest (thrown or slipped)", ["screw_seat", "rigid_overlap"],
                        "lint rule: a threaded/seated screw whose shank overlaps anything but its host (it is only "
                        "filtered against the host), and the host's own start overlaps; check the seat from geometry"),
    "mechanism_seal": ("a bag seal's lips moved apart at rest (mm)", ["seal_gap"],
                       "known checker limit for open/soft bags (see isaac_check seal notes); lint rule: seal points whose "
                       "two lips start more than ~1 mm apart, or a sealed bag holding a rigid object"),
    "mechanism_snap": ("a snap/join/plug came apart at rest", [],
                       "lint rule: port isaac_check.mechanism_static_checks (break_force >= max(5x held weight, 2 N), "
                       "parts at the mated pose, no overlap at the mated pose)"),
    "rope": ("a rope/cable drifted > 50 mm at rest", [],
             "lint rule: rod nodes not resting on a support / clamped at one end only (sag) -- measure rod node gaps "
             "the way 'floating' does for bodies"),
    "grain": ("the grain check failed (grains fell through / flung)", ["liquid", "grains_in_soft"], ""),
    "nonfinite": ("the Isaac state went non-finite", ["soft_mesh", "rigid_overlap"], ""),
    "physx_dropped": ("PhysX dropped bodies (degenerate collider)", [],
                      "lint rule: zero/near-zero size primitives, non-finite as-built poses, meshes with < 4 non-coplanar "
                      "vertices"),
    "export_failed": ("the export itself failed (exception in the exporter)", ["scene_load"],
                      "lint rule: build scene.py the way the exporter does (lint --build) and report the exception; "
                      "prompt: start isaac_try_c.sh early"),
    "empty_scene": ("no scene was built (the agent did not run)", [], "runner issue (quota/page), not a lint matter"),
    "runner": ("the attempt could not run (page did not come up, timeout)", [], "runner issue, not a lint matter"),
    "unattributed": ("the verdict counted no failing body or deformable (a mechanism, a soft piece moving < the drop "
                     "bar, or the grain check); the attempt's export is gone", [],
                     "run the digest with --attempts-host rss-d-u while D still keeps the attempts, or have the runner "
                     "keep the failing category in the verdict"),
    "other": ("failed for another reason", [], "read the examples"),
}

NOTE_LESSONS = [
    (r"contact (distance|radius)|self[-_ ]contact|re-?pack|layer pitch|1\.1 mm|rest offset|space the layers", "1 soft spacing / contact distance"),
    (r"sliver|zero-area|mesh (with|of) |re-?mesh|triangulat|edges? (of|below|<)", "2 soft mesh quality"),
    (r"capsule|roll(s|ed)? away|rolls|cylinder|pins? drift", "3 rigid on cloth rolls"),
    (r"interleav|\bedge\b|tip(s|ped|ping)?( over)?\b|fell flat|balanced|overlap|inside (another|the)|mid-air|floating", "4 stacks / overlap / balance / floating"),
    (r"screw|seat|bore|boss", "5 screw seats"),
    (r"mujoco|route|routed|soft solver", "6 soft kinds routed next to joins"),
    (r"task check|mechanism_state|commented", "7 mechanism checks"),
    (r"liquid|mpm|honey|grain", "8 liquids / grains"),
]
COVERED_LESSONS = {"1", "2", "3", "4", "5", "6", "7", "8"}


# The runner's own failure categories (status.json verdict.failure_category, from 2026-11-06) -> (meaning, lint rules)
RUNNER_CATS = {
    "isaac_rest_drift": ("rigid bodies / rods drifted past the rest bar in Isaac",
                         ["tip_edge", "floating", "rigid_overlap", "roll_on_soft", "rigid_in_soft"], ""),
    "isaac_pose": CATS["pose_error"],
    "mechanism_slip": ("a mechanism's parts moved apart at rest (or failed its static check)",
                       ["screw_seat", "seal_gap"], CATS["mechanism"][2]),
    "mechanism_break": ("a mechanism's joint broke at rest", ["screw_seat", "seal_gap"], CATS["mechanism"][2]),
    "deformable_drop": ("a soft piece dropped / went non-finite / was not simulated in Isaac",
                        ["soft_gap", "soft_contact_small", "soft_contact_large", "soft_mesh", "soft_rest_offset"], ""),
    "export_error": CATS["export_failed"],
    "validation": ("the exporter's validator failed the bundle", ["scene_load"], "read the validation.json"),
    "roundtrip_timeout": ("the USD round trip timed out (and nothing else failed)", [],
                          "exporter/round-trip performance: not a scene lesson"),
    "content_blocked": ("Azure's content filter blocked the clip's images", [], "not a lint matter"),
    "page_down": ("the page did not come up (or a repair could not start)", [], "runner issue, not a lint matter"),
    "budget_stopped": ("the retry ladder stopped at the job's time budget", [], "runner budget, not a lint matter"),
}
CATS.update({k: v for k, v in RUNNER_CATS.items() if k not in CATS})


def cat_info(c: str):
    return CATS.get(c) or (CATS["mechanism"] if c.startswith("mechanism_") else CATS["other"])


def runner_category(verdict: dict | None) -> list[str]:
    """The runner's recorded category of a failed verdict ([] when it recorded none: an older result)."""
    v = verdict or {}
    c = v.get("failure_category")
    if not c:
        return []
    return [c] + [x for x in v.get("failure_categories") or [] if x != c and x != "budget_stopped"]


def _load(p: Path):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def categorize_check(chk: dict | None, grain: dict | None, man: dict | None) -> list[str]:
    """Categories of one Isaac export's failure (empty when it passed)."""
    if chk is None:
        return ["export_failed"]
    cats = []
    if chk.get("error"):
        cats.append("export_failed")
    if not chk.get("finite", True):
        cats.append("nonfinite")
    if (chk.get("rigid_bodies_parsed_by_physx") or 0) < (chk.get("rigid_bodies_in_stage") or 0):
        cats.append("physx_dropped")
    if (man or {}).get("escaped_bodies") or float(chk.get("max_rest_drift_m") or 0) >= 1.0:
        cats.append("rigid_flung")
    rest = chk.get("rest_failures") or []
    if rest and "rigid_flung" not in cats:
        cats.append("rigid_drift")
    near = chk.get("rest_near_failures") or []
    if rest and len(near) >= 4 and len(near) >= 2 * len(rest):
        cats.append("group_settle")
    if chk.get("pose_failures"):
        cats.append("pose_error")
    for d in chk.get("deformables") or []:
        if not d.get("finite", True):
            cats.append("soft_nonfinite")
        elif not d.get("simulated", True) and not d.get("fully_pinned"):
            cats.append("soft_not_simulated")
        elif (d.get("max_point_motion_m") or 0) > 0.1 or (d.get("lowest_point_drop_m") or 0) > 0.05:
            cats.append("soft_moved")
    if chk.get("mechanisms_ok") is False or chk.get("joint_break_events"):
        types = {m.get("type") for m in chk.get("mechanisms") or [] if m.get("ok") is False}
        cats += [f"mechanism_{t}" for t in sorted(t for t in types if t)] or ["mechanism"]
    if float(chk.get("max_rope_drift_m") or 0) > 0.05:
        cats.append("rope")
    if grain and grain.get("ok") is False:
        cats.append("grain")
    if not cats and not chk.get("ok", True):
        cats.append("other")
    return sorted(set(cats))


def categorize_why(why: str) -> list[str]:
    """Categories from a retry-ladder verdict's one-line reason (attempts keep no export on the NAS)."""
    w = (why or "").lower()
    cats = []
    if re.search(r"\b0 of \d+ bodies and 0 of \d+ deformables failed", w):
        return ["unattributed"]
    for pat, c in ((r"no scene was built", "empty_scene"), (r"could not start|did not come up|timed out", "runner"), (r"export failed|isaac check raised|no isaac check", "export_failed"),
                   (r"non-finite", "nonfinite"), (r"physx dropped", "physx_dropped"), (r"deformables failed|deformable", "soft_moved"),
                   (r"moved \d+(\.\d+)? m\b|a body moved", "rigid_flung"), (r"group settling", "group_settle"),
                   (r"grain", "grain"), (r"bodies (and|failed)|of \d+ bodies", "rigid_drift")):
        if re.search(pat, w):
            cats.append(c)
    if re.search(r"(\d+) of \d+ bodies and (\d+) of \d+ deformables", w):
        nb, nd = map(int, re.search(r"(\d+) of \d+ bodies and (\d+) of \d+ deformables", w).groups())
        cats = [c for c in cats if not ((c == "rigid_drift" and nb == 0) or (c == "soft_moved" and nd == 0))]
    return sorted(set(cats)) or ["other"]


def note_lessons(text: str) -> list[str]:
    if re.match(r"\s*(LIBRARY|EXPORTER)\b", text):
        return ["library/exporter issue (not a scene lesson)"]
    t = text.lower()
    return [lab for pat, lab in NOTE_LESSONS if re.search(pat, t)]


REMOTE = r"""
import json, os, sys
out = {}
for name in sys.argv[1:]:
    base = "/home/rss/rss/attempts/" + name + "__codex"
    if not os.path.isdir(base):
        continue
    for k in sorted(os.listdir(base)):
        d = base + "/" + k + "/isaac/"
        def ld(f):
            try:
                return json.load(open(d + f))
            except Exception:
                return None
        c = ld("isaac_check.json"); g = ld("grain_check.json"); m = ld("manifest.json")
        if c is not None:
            keep = ("error", "finite", "rigid_bodies_parsed_by_physx", "rigid_bodies_in_stage", "max_rest_drift_m",
                    "rest_failures", "rest_near_failures", "pose_failures", "mechanisms_ok", "joint_break_events",
                    "max_rope_drift_m", "ok", "tolerance")
            c = {x: c.get(x) for x in keep} | {"deformables": [{y: e.get(y) for y in ("prim", "finite", "simulated",
                 "fully_pinned", "max_point_motion_m", "lowest_point_drop_m")} for e in c.get("deformables") or []]}
        out.setdefault(name, {})[k] = {"chk": c, "grain": {"ok": (g or {}).get("ok")} if g else None,
                                       "man": {"escaped_bodies": (m or {}).get("escaped_bodies")} if m else None}
print(json.dumps(out))
"""


def fetch_attempts(host: str, scenes: list[str]) -> dict:
    """The kept attempts' Isaac reports on the build host (D keeps ~/rss/attempts/<name>/<k>/isaac for a while)."""
    import subprocess

    if not scenes:
        return {}
    try:
        r = subprocess.run(["ssh", "-o", "BatchMode=yes", host, "python3", "-", *scenes], input=REMOTE,
                           capture_output=True, text=True, timeout=120)
        return json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else {}
    except Exception:  # noqa: BLE001
        return {}


def diff_lessons(diff: str) -> list[str]:
    """What a fix diff changed, as lessons: the changed lines are more telling than the boilerplate note."""
    ch = "\n".join(l for l in diff.splitlines() if l[:1] in "+-" and not l.startswith(("+++", "---")))
    if not ch:
        return []
    out = []
    if re.search(r"self_contact_radius|self_contact_margin|mirror_padding|contact_padding|contact_threshold|particle_radius", ch):
        out.append("1 soft spacing / contact distance")
    if re.search(r"\.obj|mesh|cells=|vertices|faces", ch):
        out.append("2 soft mesh quality")
    if re.search(r"rss\.(snap|join|screw|seal|stick|plug|button|switch)\(", ch):
        out.append("5 screw seats" if "screw" in ch else "7 mechanism checks")
    if re.search(r"with_backend|backends=", ch) and not out:
        out.append("6 soft kinds routed next to joins")
    if not out and re.search(r"\bat=|pose=|quat=", ch):
        out.append("4 stacks / overlap / balance / floating")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--hours", type=float, default=24.0)
    ap.add_argument("--root", default=ROOT)
    ap.add_argument("--notes", default=None, help="an operator notes file (one scene per line: '<scene> <note>')")
    ap.add_argument("--out", default=None, help="write the digest (markdown) here as well")
    ap.add_argument("--json", default=None, help="write the raw categorisation here")
    ap.add_argument("--examples", type=int, default=3)
    ap.add_argument("--attempts-host", default=None,
                    help="ssh host that keeps the retry attempts (rss-d-u): categorise failed attempts from their reports")
    args = ap.parse_args(argv)
    root = Path(args.root)
    since = time.time() - args.hours * 3600
    t0 = time.time()
    names = sorted(n for n in os.listdir(root) if "__" in n and not n.startswith("_"))
    recent = []
    for n in names:
        try:
            st = os.stat(root / n / "status.json").st_mtime
        except OSError:
            continue
        if st >= since:
            recent.append(n)
    remote = {}
    if args.attempts_host:
        need = []
        for n in recent:
            st_ = _load(root / n / "status.json") or {}
            if any((a.get("verdict") or {}).get("class") not in (None, "pass") for a in st_.get("attempts") or []):
                need.append(n)
        remote = fetch_attempts(args.attempts_host, need)
    cat_final = defaultdict(list)      # still failing as delivered
    cat_repaired = defaultdict(list)   # failed in an attempt, delivered passing
    lint_seen = defaultdict(lambda: [0, 0])  # category -> [failing scenes with lint.json, of those flagged]
    rows = []
    n_pass_first = 0
    for n in recent:
        d = root / n
        status = _load(d / "status.json") or {}
        chk = _load(d / "isaac" / "isaac_check.json")
        grain = _load(d / "isaac" / "grain_check.json")
        man = _load(d / "isaac" / "manifest.json")
        final = categorize_check(chk, grain, man) if not (chk and chk.get("ok") and (grain or {}).get("ok", True) is not False) else []
        if chk is None and (status.get("isaac") or {}).get("isaac_check_ok"):
            final = []
        # the runner's own category when it recorded one (results from 2026-11-06); the reports' otherwise
        rc = runner_category(status.get("verdict")) if final else []
        if rc:
            final = rc
        attempts = status.get("attempts") or []
        earlier = []
        kept = remote.get(n) or {}
        for k, a in enumerate(attempts):
            v = a.get("verdict") or {}
            if v.get("class") and v.get("class") != "pass":
                rep = kept.get(str(k))
                if runner_category(v):
                    earlier += runner_category(v)
                elif rep and rep.get("chk") is not None:
                    earlier += categorize_check(rep["chk"], rep.get("grain"), rep.get("man")) or ["unattributed"]
                else:
                    earlier += categorize_why(v.get("why", "") or v.get("class", ""))
        earlier = sorted(set(earlier))
        if not final and not earlier and not attempts[1:]:
            n_pass_first += 1
        for c in final:
            cat_final[c].append(n)
        for c in earlier:
            if c not in final:
                cat_repaired[c].append(n)
        lint = _load(d / "twin" / "lint.json")
        if lint and final:
            rules = {f.get("rule") for f in lint.get("findings") or [] if f.get("severity") in ("error", "warn")}
            for c in final:
                lint_seen[c][0] += 1
                if rules & set(cat_info(c)[1]):
                    lint_seen[c][1] += 1
        rows.append({"scene": n, "final": final, "earlier": earlier, "tolerance": (chk or {}).get("tolerance"),
                     "attempts": [((a.get("mode"), (a.get("verdict") or {}).get("class"))) for a in attempts]})
    # hand-fix notes in the window
    notes = []
    for n in names:
        for rel in ("HANDFIX.md", "isaac/SOFTFIX.md", "SOFT_MOTION_NOTE.md", "CLOTH_NOTE.md"):
            p = root / n / rel
            try:
                mt = os.stat(p).st_mtime
            except OSError:
                continue
            if mt >= since:
                txt = p.read_text(errors="replace")
                body = " ".join(l.strip() for l in txt.splitlines() if l.strip() and not l.startswith("#"))
                if rel == "isaac/SOFTFIX.md" and "change to scene.py" not in body:
                    continue  # a plain re-export with the exporter's soft fix: no scene lesson in it
                diff = ""
                for dn in ("adjust.diff", "handfix.diff"):
                    try:
                        diff = (root / n / dn).read_text(errors="replace")
                        break
                    except OSError:
                        pass
                les = diff_lessons(diff) or note_lessons(body) or (["1 soft spacing / contact distance"] if rel in ("SOFT_MOTION_NOTE.md",
                                                                                          "CLOTH_NOTE.md") else [])
                notes.append({"scene": n, "file": rel, "lessons": les, "text": body[:400]})
    if args.notes and os.path.exists(args.notes):
        for line in open(args.notes, errors="replace"):
            if line.strip():
                sc, _, txt = line.strip().partition(" ")
                notes.append({"scene": sc, "file": os.path.basename(args.notes), "lessons": note_lessons(txt),
                              "text": txt[:400]})

    # ---- the digest
    L = []
    L.append(f"# Lessons digest -- last {args.hours:g} h (to {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())})\n")
    n_fail = sum(1 for r in rows if r["final"])
    n_rep = sum(1 for r in rows if not r["final"] and r["earlier"])
    L.append(f"{len(rows)} scene(s) delivered or updated; {n_fail} still failing a gate; {n_rep} failed an attempt and "
             f"were repaired by the retry ladder; {n_pass_first} passed first time.\n")
    L.append("## Failure categories\n")
    L.append("| category | still failing | repaired | covered by lint | examples |")
    L.append("|---|---:|---:|---|---|")
    allc = sorted(set(cat_final) | set(cat_repaired), key=lambda c: -(len(cat_final[c]) + len(cat_repaired[c])))
    for c in allc:
        meaning, rules, _ = cat_info(c)
        cov = ", ".join(rules) if rules else "**no**"
        seen = lint_seen.get(c)
        if seen and seen[0]:
            cov += f" (lint.json present on {seen[0]}; flagged {seen[1]})"
        ex = (cat_final[c] + cat_repaired[c])[: args.examples]
        L.append(f"| {c}: {meaning} | {len(cat_final[c])} | {len(cat_repaired[c])} | {cov} | "
                 + ", ".join(e.replace("openaoe__raw_", "oa:").replace("egoinfinity__", "ego:") for e in ex) + " |")
    if not allc:
        L.append("| (none) | 0 | 0 | | |")
    unc = [c for c in allc if not cat_info(c)[1]]
    L.append("\n## Not covered by the linter: suggested rules / prompt lessons\n")
    if unc:
        for c in unc:
            L.append(f"- **{c}** ({len(cat_final[c]) + len(cat_repaired[c])}): {cat_info(c)[2]}")
    else:
        L.append("- every category seen in the window has a lint rule.")
    L.append("\n## Hand-fix notes in the window\n")
    if notes:
        by = defaultdict(int)
        for nt in notes:
            for l_ in nt["lessons"] or ["(none)"]:
                by[l_] += 1
        L.append("By lesson: " + "; ".join(f"{k}: {v}" for k, v in sorted(by.items())) + "\n")
        shown = [nt for nt in notes if not nt["lessons"]] + [nt for nt in notes if nt["lessons"] and nt["file"] != "SOFT_MOTION_NOTE.md"]
        for nt in shown[:25]:
            les = ", ".join(nt["lessons"]) or "**no lesson matched: candidate for a new rule**"
            L.append(f"- {nt['scene']} ({nt['file']}): lessons {les}. {nt['text'][:220]}")
        unmatched = [nt for nt in notes if not nt["lessons"]]
        enc = [nt for nt in notes if any(l_[:1].isdigit() for l_ in nt["lessons"])]
        L.append(f"\n{len(notes)} note(s); {len(enc)} match a lesson the linter encodes, "
                 f"{len(notes) - len(enc) - len(unmatched)} are library/exporter issues, {len(unmatched)} match none "
                 "(read those: each is a candidate lint rule or prompt lesson).")
    else:
        L.append("- none")
    L.append(f"\n({time.time() - t0:.0f} s)")
    text = "\n".join(L)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n")
    if args.json:
        Path(args.json).write_text(json.dumps({"rows": rows, "notes": notes,
                                               "final": {k: v for k, v in cat_final.items()},
                                               "repaired": {k: v for k, v in cat_repaired.items()}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
