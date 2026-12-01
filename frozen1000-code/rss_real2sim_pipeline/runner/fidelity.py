"""Scene fidelity (user rule of 2026-11-07): the build's hour is for physics AND matching the video, together.

- ``shortfall(twin)``: why an agent that stopped before its deadline has not done the minimum (fewer than
  MIN_COMPARE_ROUNDS render-and-compare rounds, no FIDELITY.md, or FIDELITY.md rows not matched). The runner then
  continues the session (``continuation_note``) in the same twin, up to the deadline.
- ``eval_objects(src)``: for an eval rebuild, the object list of its eval package as given in the brief
  (previous_attempts.md: "Objects in that task definition", the (a) really-soft / (b) rigid-in-reality lists), or an
  ``eval_objects.json`` beside it.
- ``object_gate(...)``: the twin's built entities (lint.json's facts.specs, read from the built scene; scene.py as a
  fallback) against that list. Fails on a missing task object (role target/destination/source/tool), a numbered
  group built with fewer than half its members, or a rigid object built as a soft kind.

Imported once by runner.py at start (not reloaded live): an error here cannot reach a running runner.
Every public function is defensive; the runner wraps calls in try/except as well.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    from softclass import classify as soft_classify  # the eval rebuild generator's soft/rigid classifier
except Exception:  # noqa: BLE001
    soft_classify = None

MIN_COMPARE_ROUNDS = 4
REQUIRED_ROLES = {"target", "destination", "source", "tool", "manipulated", "container"}
# a rigid thing built as one of these kinds fails the gate (rods/ropes are not counted: a cable is a rod)
FLAG_SOFT = {"cloth", "paper", "bag", "tape", "soft"}
SOFT_KINDS = FLAG_SOFT | {"rod"}
RIGID_PTYPES = {"rigid", "articulated", "rigid_body", "articulated_rigid_body", "rigid_breakable",
                "rigid_fluid_container"}

# words that tell two instances apart (old/new cartridge, left/right sheet): kept for naming, ignored for weak matches
POS = {"left", "right", "old", "new", "first", "second", "third", "top", "bottom", "front", "back", "upper", "lower"}
STOP = {"small", "large", "big", "tiny", "black", "white", "red", "blue", "green",
        "yellow", "orange", "pink", "purple", "grey", "gray", "brown", "beige", "clear", "dark", "light",
        "near", "far", "mid", "middle", "center", "centre", "inner", "outer", "loose", "sorted", "unsorted", "finished", "unfinished", "full",
        "empty", "main", "extra", "spare", "other", "the", "of", "on", "in", "with", "and", "obj", "object",
        "item", "piece", "part", "initial", "final", "start", "end", "held", "used", "replacement", "a", "an"}
GROUP = {"pile", "stack", "batch", "heap", "set", "group", "bundle", "row", "layer", "bunch", "collection", "array"}


# ------------------------------------------------------------------------------------------------ names
def tokens(name: str, keep_group: bool = True) -> list[str]:
    """Normalised name tokens: lower case, split on non-alphanumerics and camelCase, numbering stripped
    ("card2" -> "card", "tag_01" -> "tag"), a plural s dropped, adjectives/colours/positions dropped."""
    s = re.sub(r"([a-z])([A-Z])", r"\1_\2", str(name or "")).lower()
    out = []
    for t in re.split(r"[^a-z0-9]+", s):
        t = re.sub(r"\d+$", "", t)
        if not t or t.isdigit() or t in STOP or len(t) < 2:
            continue
        if len(t) > 3 and t.endswith("s") and not t.endswith("ss"):
            t = t[:-1]
        if not keep_group and t in GROUP:
            continue
        out.append(t)
    return out


def base_key(name: str) -> str:
    return "_".join(tokens(name))


def _head(toks: list[str]) -> str | None:
    core = [t for t in toks if t not in GROUP]
    return core[-1] if core else (toks[-1] if toks else None)


def strong_score(obj: str, ent: str) -> float:
    """> 0 when ``ent`` names ``obj`` (all of the object's name words are in the entity's, or the entity's are a
    subset of the object's and include its head noun); the Jaccard overlap, 1.0 for the same normalised name."""
    o, e = set(tokens(obj)), set(tokens(ent))
    if not o or not e:
        return 0.0
    if o <= e or (e <= o and _head(tokens(obj)) in e):
        return len(o & e) / len(o | e)
    return 0.0


def weak_match(obj: str, ent: str) -> bool:
    o = {t for t in tokens(obj, keep_group=False) if len(t) >= 3 and t not in POS}
    e = {t for t in tokens(ent, keep_group=False) if len(t) >= 3 and t not in POS}
    return bool(o & e)


# ------------------------------------------------------------------------------------------------ FIDELITY.md
_Y = re.compile(r"^\s*(y|yes|ok|true|matched|match|done|✓|✔|✅)\b", re.I)
_N = re.compile(r"^\s*(n|no|false|partial|partly|approx|mismatch|missing|✗|✘|❌|~)", re.I)


def _yn(cell: str) -> str:
    c = (cell or "").strip().strip("*_` ")
    if _Y.match(c) or c in ("✓", "✔", "✅"):
        return "Y"
    if _N.match(c):
        return "N"
    return "?"


def read_fidelity(twin: Path) -> dict:
    """FIDELITY.md's table: rows with object, scene names, present/shape/colour (Y, N or ?), count, notes; the
    rows not matched; the known-differences text."""
    p = Path(twin) / "FIDELITY.md"
    out: dict = {"exists": p.exists(), "rows": [], "unmatched": []}
    if not p.exists():
        return out
    try:
        text = p.read_text(errors="replace")
        out["mtime"] = p.stat().st_mtime
    except OSError as exc:
        out["error"] = str(exc)
        return out
    cols = None
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c or "-") for c in cells):
            continue  # the separator row
        low = [c.lower() for c in cells]
        if any("present" in c for c in low) and any("shape" in c for c in low):  # a header row
            cols = {}
            for k, c in enumerate(low):
                for key, test in (("present", "present" in c), ("count", "count" in c), ("shape", "shape" in c),
                                  ("colour", "colo" in c or "texture" in c), ("notes", "note" in c),
                                  ("names", "scene" in c or ("name" in c and "object" not in c)),
                                  ("object", "object" in c or c in ("name", "thing", "item"))):
                    if test:
                        cols.setdefault(key, k)
                        break
            cols.setdefault("object", 0)
            continue
        if cols is None:
            continue
        get = lambda k: cells[cols[k]] if k in cols and cols[k] < len(cells) else ""  # noqa: E731
        row = {"object": get("object"), "names": get("names"), "present": _yn(get("present")),
               "count": get("count"), "shape": _yn(get("shape")), "colour": _yn(get("colour")),
               "notes": get("notes")[:200]}
        if not row["object"]:
            continue
        out["rows"].append(row)
        bad = [k for k in ("present", "shape", "colour") if k in cols and row[k] != "Y"]
        if bad:
            out["unmatched"].append({"object": row["object"], "not": bad, "notes": row["notes"][:120]})
    m = re.search(r"^#+\s*known differences\s*$(.*?)(?=^#+\s|\Z)", text, re.I | re.M | re.S)
    if m:
        out["known_differences"] = m.group(1).strip()[:1500]
    return out


def compare_rounds(twin: Path) -> int:
    run = Path(twin) / "run"
    if not run.exists():
        return 0
    return max(len(list(run.glob("cmp_*_beside.png"))), len(list(run.glob("cmp_*_look.png"))))


def latest_compare(twin: Path) -> str | None:
    run = Path(twin) / "run"
    pics = sorted(run.glob("cmp_*_beside.png")) if run.exists() else []
    return f"run/{pics[-1].name}" if pics else None


def shortfall(twin: Path) -> list[str]:
    """Why the session has not done the minimum yet ([] when it has)."""
    why = []
    n = compare_rounds(twin)
    if n < MIN_COMPARE_ROUNDS:
        why.append(f"only {n} render-and-compare round(s) (at least {MIN_COMPARE_ROUNDS})")
    f = read_fidelity(twin)
    if not f["exists"]:
        why.append("no FIDELITY.md")
    elif not f["rows"]:
        why.append("FIDELITY.md has no object table (| object | scene.py names | present | count | shape matched | "
                   "colour matched | notes |)")
    elif f["unmatched"]:
        names = ", ".join(f"{u['object']} ({'/'.join(u['not'])})" for u in f["unmatched"][:12])
        why.append(f"FIDELITY.md lists {len(f['unmatched'])} object(s) not matched: {names}")
    return why


def progress_mark(twin: Path) -> tuple:
    f = Path(twin) / "FIDELITY.md"
    try:
        mt = f.stat().st_mtime
    except OSError:
        mt = None
    try:
        sm = (Path(twin) / "scene.py").stat().st_mtime
    except OSError:
        sm = None
    return compare_rounds(twin), mt, sm


CONTINUE_NOTE = """CONTINUING THIS BUILD (the runner, rule of 2026-11-07). Your session stopped at {stopped} with about \
{minutes} minutes still left before the deadline ({deadline}); the hour is for physics and fidelity together, and \
the minimum is not done yet:
{reasons}

Carry on in this folder; do not start over. Keep improving fidelity per FIDELITY.md and the latest compare \
({latest}): every object seen in the video present, with the right count, size, shape (crumpled / bunched / heaped \
as shown, never a flat or simplified stand-in), arrangement and colour/texture. Re-check physics for each change \
(`./ctl check --steps 100 --object <what you changed and its neighbours>`: penetration, rest and finite_after PASS; \
the Isaac check `~/rss/runner/isaac_try_c.sh start` / `result` after the last physics change), then compare again \
(`./ctl compare ...`) and look at the picture. Update FIDELITY.md after every compare round (its table: object | \
scene.py names | present | count (video / scene) | shape matched | colour matched | notes, then "## Known \
differences"), and keep REPORT.md and task.json current. Stop early only when FIDELITY.md shows every object \
matched after at least {min_rounds} compare rounds and the checks pass; otherwise work until about 10 minutes before \
the deadline, then finalise REPORT.md, task.json and FIDELITY.md. Remember the tiled renderer draws soft bodies \
white: check their colour in scene.py and their shape by geometry.
"""


def continuation_note(twin: Path, reasons: list[str], minutes: int, deadline: str, stopped: str) -> str:
    return CONTINUE_NOTE.format(stopped=stopped, minutes=minutes, deadline=deadline,
                                reasons="\n".join(f"- {r}" for r in reasons),
                                latest=latest_compare(twin) or "none yet", min_rounds=MIN_COMPARE_ROUNDS)


# ------------------------------------------------------------------------------------------------ eval objects
_OBJ = re.compile(r"^- ([A-Za-z0-9_][\w.\-]*): ?(.*)$")


def _names_after(text: str, head: str) -> list[str]:
    """The comma list on the line(s) right after a heading line of the brief (until a blank line or 'Never')."""
    i = text.find(head)
    if i < 0:
        return []
    lines = text[i:].split("\n")
    # the heading runs over several lines and ends with ":"; the names follow it
    end = next((k for k, l in enumerate(lines[:12]) if l.rstrip().endswith(":")), None)
    if end is None:
        return []
    buf = []
    for line in lines[end + 1:]:
        if not line.strip() or line.startswith("Never") or line.startswith("("):
            break
        buf.append(line.strip())
    out = []
    for x in " ".join(buf).split(","):
        x = x.strip()
        if re.fullmatch(r"[A-Za-z0-9_][\w.\-]*", x):
            out.append(x)
    return out


def eval_objects(*dirs: Path) -> dict | None:
    """The eval package's object list for an eval rebuild, or None for any other scene. Looks for eval_objects.json
    ({"eval", "id", "objects": [{id, description, role, physics_type}], "soft", "rigid"}) and previous_attempts.md /
    PREVIOUS_ATTEMPTS.md in the given folders (the source folder first)."""
    for d in dirs:
        if d is None:
            continue
        d = Path(d)
        j = d / "eval_objects.json"
        if j.exists():
            try:
                info = json.loads(j.read_text())
                info.setdefault("source", str(j))
                return info
            except ValueError:
                pass
        for fn in ("previous_attempts.md", "PREVIOUS_ATTEMPTS.md"):
            f = d / fn
            if not f.exists():
                continue
            text = f.read_text(errors="replace")
            m = re.search(r"evaluation\s+cohort\s+(eval_\d+)\s+as\s+([\w\-]+?)\.?\s", text)
            if not m:
                continue
            objs, sec = [], text.split("Objects in that task definition:", 1)
            truncated = False
            if len(sec) == 2:
                for line in sec[1].split("\n"):
                    if not line.strip():
                        if objs:
                            break
                        continue
                    if line.startswith("- ..."):
                        truncated = True
                        break
                    mm = _OBJ.match(line)
                    if not mm:
                        break
                    oid, rest = mm.group(1), mm.group(2)
                    desc, role, ptype = rest, None, None
                    k = rest.rfind(" (role ")
                    if k >= 0:
                        desc = rest[:k]
                        inner = rest[k + 7:].split(")", 1)[0]
                        role, _, ptype = (x.strip() for x in inner.partition(","))
                    objs.append({"id": oid, "description": desc.strip(), "role": role, "physics_type": ptype or None})
            soft = _names_after(text, "(a) REALLY SOFT")
            rigid = _names_after(text, "(b) RIGID IN REALITY")
            return {"eval": m.group(1), "id": m.group(2), "objects": objs, "soft": soft, "rigid": rigid,
                    "truncated": truncated, "source": str(f)}
    return None


def object_rigid(o: dict, rigid_list: set, soft_list: set) -> bool:
    """A rigid object of the eval list: in the brief's (b) rigid-in-reality list, or one the classifier calls rigid
    whose physics type is rigid/articulated (an object of a deformable type is never called rigid from its name)."""
    oid = o["id"]
    if oid in rigid_list:
        return True
    if oid in soft_list:
        return False
    if (o.get("physics_type") or "").strip() not in RIGID_PTYPES:
        return False
    if soft_classify is None:
        return True
    try:
        return soft_classify(oid, o.get("description") or "") == "rigid"
    except Exception:  # noqa: BLE001
        return True


# ------------------------------------------------------------------------------------------------ scene entities
_DOM = (("Cloth", "cloth"), ("Paper", "paper"), ("Bag", "bag"), ("Rod", "rod"), ("Tape", "tape"), ("Soft", "soft"),
        ("Sponge", "soft"), ("Heap", "granular"), ("Granular", "granular"), ("Liquid", "liquid"))
_CALL_KIND = {"sponge": "soft", "soft": "soft", "softbody": "soft", "soft_body": "soft", "foam": "soft",
              "cloth": "cloth", "sheet": "cloth", "towel": "cloth", "garment": "cloth", "paper": "paper",
              "tape": "tape", "bag": "bag", "rod": "rod", "rope": "rod", "cable": "rod", "heap": "granular"}
_NOT_ENTITY = {"snap", "join", "screw", "seal", "stick", "plug", "button", "switch", "latch", "camera", "region",
               "backend", "Scene", "light"}


def _kind(cls: str, mat_cls: str = "", domain: str | None = None) -> str:
    if domain in SOFT_KINDS or domain in ("granular", "liquid"):
        return domain
    for c in (cls or "", mat_cls or ""):
        for k, d in _DOM:
            if k in c:
                return d
    if "Articulated" in (cls or ""):
        return "articulated"
    if "Static" in (cls or ""):
        return "static"
    return "rigid"


def _cell_entities(twin: Path) -> dict:
    """2026-11-07: entities the scene's cell adds itself (no rss.<kind>("name") call in scene.py): a library bench cell
    (bench_075, bench_0728, ...) builds a static work surface named "table". Without this the eval object gate failed
    scenes whose FIDELITY.md correctly maps the work surface to the cell's `table`."""
    try:
        src = (Path(twin) / "scene.py").read_text(errors="replace")
    except OSError:
        return {}
    m = re.search(r"""\bcell\s*=\s*["']([\w\-]+)["']""", src)
    if m and m.group(1).lower() not in ("void", "none", "empty"):
        return {"table": "static"}
    return {}


def scene_entities(twin: Path, lint_fresh: bool = True) -> dict:
    res = _scene_entities(twin, lint_fresh)
    ents = res.get("entities")
    if isinstance(ents, dict):
        for n, k in _cell_entities(twin).items():
            ents.setdefault(n, k)
    return res


def _scene_entities(twin: Path, lint_fresh: bool = True) -> dict:
    """{"source": "lint.json" | "scene.py", "entities": {name: kind}}: the built scene's entities from
    twin/lint.json (facts.specs, written by the runner's lint on the live page or --static), else names found in
    scene.py's rss.<kind>("name", ...) / name="..." calls (dynamic names are missed there)."""
    twin = Path(twin)
    lj = twin / "lint.json"
    if lint_fresh and lj.exists():
        try:
            specs = (json.loads(lj.read_text()).get("facts") or {}).get("specs") or {}
            if specs:
                return {"source": "lint.json", "entities": {
                    n: _kind(v.get("cls", ""), v.get("mat_cls", ""), v.get("domain")) for n, v in specs.items()}}
        except (OSError, ValueError, AttributeError):
            pass
    ents: dict = {}
    try:
        src = (twin / "scene.py").read_text(errors="replace")
    except OSError:
        return {"source": "none", "entities": {}}
    src = "\n".join(l for l in src.splitlines() if not l.lstrip().startswith("#"))
    for m in re.finditer(r"rss\.(\w+)\(\s*(?:name\s*=\s*)?[\"']([A-Za-z_][\w\-]*)[\"']", src):
        call, nm = m.group(1), m.group(2)
        if call in _NOT_ENTITY:
            continue
        ents.setdefault(nm, _CALL_KIND.get(call.lower(), "rigid"))
    for m in re.finditer(r"\bname\s*=\s*[\"']([A-Za-z_][\w\-]*)[\"']", src):
        ents.setdefault(m.group(1), "rigid")
    return {"source": "scene.py", "entities": ents}


def _mapped(rows: list[dict], ents: dict) -> dict:
    """FIDELITY.md's own mapping: object (normalised) -> the existing entities its 'scene.py names' cell lists."""
    out: dict = {}
    for r in rows:
        cell = r.get("names") or ""
        found = set()
        for t in re.split(r"[\s,;`/]+|\.\.\.|…", cell):
            t = t.strip("`*()[] ")
            if t in ents:
                found.add(t)
                if re.search(r"\d+$", t) and ("..." in cell or "…" in cell or "-" in cell):
                    pre = re.sub(r"\d+$", "", t)
                    found |= {e for e in ents if re.fullmatch(re.escape(pre) + r"\d+", e)}
        if found:
            out.setdefault(base_key(r["object"]), set()).update(found)
    return out


def object_gate(info: dict, ents_info: dict, fid: dict | None = None) -> dict:
    """The eval object checklist. Returns {fail, why, missing, missing_support, count_short, rigid_as_soft, extra,
    matched, n_objects, entity_source}; fail only on missing task objects, short numbered groups and rigid-as-soft."""
    ents: dict = ents_info.get("entities") or {}
    src = ents_info.get("source")
    objs = [o for o in info.get("objects") or [] if o.get("id")]
    rigid_list, soft_list = set(info.get("rigid") or []), set(info.get("soft") or [])
    # objects only named in the (a)/(b) lists (a truncated object list): checked too, without a role
    listed = {o["id"] for o in objs}
    for n in sorted(rigid_list | soft_list):
        if n not in listed:
            objs.append({"id": n, "description": "", "role": None, "physics_type": None, "from_list": True})
    mapping = _mapped((fid or {}).get("rows") or [], ents)
    res: dict = {"n_objects": len(objs), "n_entities": len(ents), "entity_source": src, "missing": [],
                 "missing_support": [], "count_short": [], "rigid_as_soft": [], "matched": {}}
    used: set = set()
    groups: dict = {}
    claimed: set = set()  # each object's best-named entities: not available to another object's weak match
    for o in objs:
        sc = {e: strong_score(o["id"], e) for e in ents}
        if any(v > 0 for v in sc.values()):
            top = max(sc.values())
            claimed |= {e for e, v in sc.items() if v >= top - 1e-9}
    for o in objs:
        oid = o["id"]
        scores = {e: strong_score(oid, e) for e in ents}
        strong = {e for e, s in scores.items() if s > 0}
        mapped = set()
        for k, v in mapping.items():
            if k == base_key(oid) or strong_score(oid, k) > 0 or strong_score(k, oid) > 0:
                mapped |= v
        weak = {e for e in ents if e not in claimed and weak_match(oid, e)} if not (strong or mapped) else set()
        hit = strong | mapped | weak
        used |= hit
        res["matched"][oid] = sorted(hit)[:8] + ([f"... {len(hit)} in all"] if len(hit) > 8 else [])
        role = (o.get("role") or "").strip().lower()
        required = role in REQUIRED_ROLES or (not role)  # a truncated line / list-only object: required
        if not hit:
            (res["missing"] if required else res["missing_support"]).append(oid)
        if re.search(r"\d+$", oid) and required:
            g = groups.setdefault(base_key(oid), {"ids": [], "ents": set()})
            g["ids"].append(oid)
            g["ents"] |= strong | mapped
        # rigid built soft: the best-named entities (or the FIDELITY.md mapping) are all a flagged soft kind
        if object_rigid(o, rigid_list, soft_list):
            best = set()
            if strong:
                top = max(scores[e] for e in strong)
                best = {e for e in strong if scores[e] >= top - 1e-9}
            cand = best or mapped
            if cand and all(ents.get(e) in FLAG_SOFT for e in cand):
                res["rigid_as_soft"].append({"object": oid, "built_as": sorted({f"{e} ({ents[e]})" for e in cand})[:5]})
    for key, g in groups.items():
        n, k = len(g["ids"]), len(g["ents"])
        if n >= 2 and k < math.ceil(n / 2):
            res["count_short"].append({"group": key, "eval_count": n, "scene_count": k})
    res["extra"] = sorted(e for e in ents if e not in used)[:40]
    res["n_extra"] = sum(1 for e in ents if e not in used)
    if src != "lint.json":
        # names read from scene.py miss every dynamically named entity: missing/count are advisory there
        res["advisory_only"] = ["missing", "count_short"]
        gating_missing, gating_count = [], []
    else:
        gating_missing, gating_count = res["missing"], res["count_short"]
    parts = []
    if gating_missing:
        parts.append(f"missing task objects: {', '.join(gating_missing[:12])}")
    if gating_count:
        parts.append("too few of: " + ", ".join(f"{c['group']} ({c['scene_count']} of {c['eval_count']})"
                                                for c in gating_count[:6]))
    if res["rigid_as_soft"]:
        parts.append("rigid objects built soft: " + ", ".join(
            f"{r['object']} as {', '.join(r['built_as'])}" for r in res["rigid_as_soft"][:6]))
    res["fail"] = bool(parts)
    res["why"] = "; ".join(parts)
    return res


def gate_text(g: dict) -> str:
    """What failed, for the repair/rebuild agent."""
    lines = ["The object checklist against the evaluation package's object list FAILED (the Isaac physics check "
             "passed):"]
    for oid in g.get("missing") or []:
        lines.append(f"- MISSING: {oid} -- not in the scene (no entity of that name or kind, and FIDELITY.md maps "
                     "none to it). Build it as the video shows it.")
    for c in g.get("count_short") or []:
        lines.append(f"- TOO FEW: {c['group']}: the eval list has {c['eval_count']}, the scene {c['scene_count']}.")
    for r in g.get("rigid_as_soft") or []:
        lines.append(f"- RIGID BUILT SOFT: {r['object']} is a hard object in reality and was built as "
                     f"{', '.join(r['built_as'])}. Build it as a rigid body (or articulated) with its real shape.")
    lines.append("Name matching is tolerant (case, numbering and adjectives ignored); FIDELITY.md's 'scene.py names' "
                 "column maps an eval object to the entities that make it up. Use the eval list's object names in "
                 "FIDELITY.md's object column.")
    return "\n".join(lines)


FIDELITY_REPAIR_PROMPT = """REPAIR SESSION (fidelity). This twin was built in an earlier session and passed the Isaac \
physics check, but the object checklist against the evaluation package's object list failed. Fix exactly that, in \
place; the rest of the scene stays as it is.

{report}

Start: `./ctl status --wait`, read REPORT.md, FIDELITY.md, scene.py and task.json; open the latest compare picture \
and cut stills of each missing object from the clip (`./ctl ref frames ...`). Add each missing object as the video \
shows it (its real kind -- hard things rigid, soft things the right soft kind -- size, shape, place and colour), \
one at a time, each checked with `./ctl check --steps 100 --object <it and its neighbours>` (penetration, rest and \
finite_after PASS) and a `./ctl compare`. Run the Isaac check (`~/rss/runner/isaac_try_c.sh start` / `result`) after \
the last change. Update FIDELITY.md (eval object names in its object column, the entities in 'scene.py names'), \
task.json if an object it names changed, and add a short "## Repair" section to REPORT.md.

RULES (checked automatically; a repair that breaks one is thrown away): do not remove, rename, freeze (static, \
fixed, kinematic, welded) or soften anything that is there; do not change a soft thing into a rigid one or back; \
stay inside this folder.

Time: until {deadline} (about {minutes} minutes); check with `date`.

The original batch instructions follow, for reference (the deliverables and rules there still hold):

"""


def advisory(twin: Path) -> dict:
    """FIDELITY.md's table and the compare rounds, for status.json (non-eval scenes: recorded, never a gate)."""
    f = read_fidelity(twin)
    return {"fidelity_md": f["exists"], "rounds": compare_rounds(twin), "rows": f["rows"][:80],
            "n_rows": len(f["rows"]), "unmatched": f["unmatched"][:40],
            "known_differences": f.get("known_differences"), "gated": False}
