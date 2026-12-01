"""Offline tests of the fidelity changes (runner.run_agent continuation, the eval object gate, do_job wiring).

Run on E as rss:  RSS_ROOT=<dev>/root python test_fid.py <dev>
Uses a fake claude CLI (fake_claude.py); no API calls, no pages, no Isaac (those calls are stubbed).
"""
import json, os, shutil, sys, time
from pathlib import Path

DEV = Path(sys.argv[1]).resolve()
ROOT = DEV / "root"
os.environ["RSS_ROOT"] = str(ROOT)
os.environ["RSS_CLAUDE_BIN"] = str(DEV / "test" / "fake_claude.py")
os.environ["RSS_CLAUDE_KEYS"] = str(DEV / "test" / "dummy_key.env")
sys.path.insert(0, str(DEV / "runner"))
import runner  # noqa: E402
import fidelity  # noqa: E402

FAILS = []


def check(cond, what):
    print(("PASS " if cond else "FAIL ") + what, flush=True)
    if not cond:
        FAILS.append(what)


def fake_log():
    p = Path(os.environ["FAKE_LOG"])
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def setup_fake(tag, steps):
    d = DEV / "work" / tag
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    os.environ.update(FAKE_SCEN=str(d / "scen.json"), FAKE_STATE=str(d / "state"), FAKE_LOG=str(d / "calls.jsonl"))
    (d / "scen.json").write_text(json.dumps(steps))
    return d


ALL_Y = [["printer", "Y", "Y", "Y"], ["paper_stack", "Y", "Y", "Y"]]
ONE_N = [["printer", "Y", "Y", "Y"], ["paper_stack", "Y", "N", "Y"]]


def agent_case(tag, steps, mode="build", minutes=60):
    d = setup_fake(tag, steps)
    twin, logs = d / "twin", d / "logs"
    twin.mkdir(); logs.mkdir()
    runs = runner.run_agent(tag, "claude", Path(os.environ["RSS_CLAUDE_KEYS"]), twin, runner.base_env(0), logs,
                            "FULL PROMPT\n## The method\n...", time.time() + minutes * 60, mode=mode)
    return runs, fake_log(), twin


# ---------------------------------------------------------------- 1. minimum effort / continuation
print("== continuation (run_agent with a fake claude)")
runs, calls, twin = agent_case("early_no_fid", [{"compares": 2}, {"compares": 2, "fidelity": ALL_Y}])
check([r["kind"] for r in runs] == ["first", "fidelity_continuation"], f"too-early exit (2 rounds, no FIDELITY.md) continued: {[r['kind'] for r in runs]}")
check(calls[1]["continuing"] and not calls[1]["has_full_prompt"] and "--resume" in calls[1]["argv"]
      and calls[1]["argv"][calls[1]["argv"].index("--resume") + 1] == "sess-0",
      "claude continuation resumes its own session (--resume sess-0) with the short note")
print("   continuation note head:", calls[1]["prompt_head"][:150].replace("\n", " "))
check(fidelity.shortfall(twin) == [], "after 4 rounds + all-Y FIDELITY.md: no shortfall, stopped")

runs, calls, _ = agent_case("rounds_ok_no_fid", [{"compares": 5}, {"compares": 0, "fidelity": ALL_Y}])
check(len(runs) == 2 and calls[1]["reasons"] == ["- no FIDELITY.md"],
      f"5 rounds but no FIDELITY.md: still continued (FIDELITY.md required): {calls[1]['reasons']}")

runs, calls, _ = agent_case("unmatched_stuck", [{"compares": 4, "fidelity": ONE_N}, {"compares": 0}])
check([r["kind"] for r in runs] == ["first", "fidelity_continuation"]
      and "paper_stack (shape)" in calls[1]["reasons"][0],
      f"unmatched row -> continued once, then a continuation that changed nothing stops: {[r['kind'] for r in runs]}")

runs, calls, _ = agent_case("max_conts", [{"compares": 1}])
check(len(runs) == 1 + runner.MAX_FIDELITY_CONTINUATIONS,
      f"cap: {runner.MAX_FIDELITY_CONTINUATIONS} continuations at most ({len(runs)} sessions)")

runs, calls, _ = agent_case("repair_mode", [{"compares": 1}], mode="repair")
check(len(runs) == 1, "repair mode: never continued")
runs, calls, _ = agent_case("retrofit_mode", [{"compares": 1}], mode=None)
check(len(runs) == 1, "retrofit (mode None): never continued")

runs, calls, _ = agent_case("near_deadline", [{"compares": 1}], minutes=6)
check(len(runs) == 1, "under 8 min left: not continued")

runs, calls, _ = agent_case("resume_fails", [{"compares": 1}, {"error": True, "exit": 1, "deliver": False},
                                              {"compares": 3, "fidelity": ALL_Y}])
check([r["kind"] for r in runs] == ["first", "fidelity_continuation", "fidelity_continuation"]
      and calls[2]["has_full_prompt"] and calls[2]["continuing"] and "--resume" not in calls[2]["argv"],
      "a failed --resume falls back to a fresh session (note + full prompt)")

runs, calls, _ = agent_case("error_restart", [{"deliver": False, "error": True, "exit": 1},
                                              {"compares": 4, "fidelity": ALL_Y}])
check([r["kind"] for r in runs] == ["first", "restart"] and "CONTINUING: an earlier session" in calls[1]["prompt_head"],
      "an error exit before delivering still gets the old RESUME_NOTE restart")

runs, calls, _ = agent_case("good_first", [{"compares": 4, "fidelity": ALL_Y}])
check(len(runs) == 1, "4 rounds + all matched: stops early with no continuation")

# ---------------------------------------------------------------- 2. FIDELITY.md parsing
print("== FIDELITY.md parsing")
t = DEV / "work" / "fidmd"; shutil.rmtree(t, ignore_errors=True); t.mkdir(parents=True)
(t / "FIDELITY.md").write_text("""# Fidelity
| Object | scene.py names | Present (Y/N) | Count (video / scene) | Shape matched | Colour matched | Notes |
|:--|--|:-:|--|--|--|--|
| crumpled tissue | tissue_0 | **Y** | 1 / 1 | yes | Y | wadded |
| towel | towel | Y | 1/1 | partial | Y | not bunched enough |
| tag heap | tag_00 ... tag_39 | Y | ~40 / 40 | Y | | |

## Known differences
- towel folds too regular
""")
f = fidelity.read_fidelity(t)
check(len(f["rows"]) == 3 and [u["object"] for u in f["unmatched"]] == ["towel", "tag heap"]
      and f["rows"][0]["count"] == "1 / 1" and f["known_differences"].startswith("- towel"),
      f"table parsed (3 rows; unmatched towel=partial shape, tag heap=blank colour): {f['unmatched']}")

# ---------------------------------------------------------------- 3. object gate on real twins
print("== object gate")
TW = Path("/home/rss/rss/robosimstudio/examples/live/twins")
for tw in sorted(TW.glob("egoinfinity__*__claude")):
    sid = tw.name.rsplit("__", 1)[0]
    info = fidelity.eval_objects(Path("/home/rss/rss/sources") / sid, tw)
    ents = fidelity.scene_entities(tw)
    g = fidelity.object_gate(info, ents, fidelity.read_fidelity(tw)) if info else None
    print(f"   {sid[13:30]}: {info and len(info['objects'])} eval objects, {len(ents['entities'])} entities "
          f"({ents['source']}) -> fail={g and g['fail']} {g and g['why'][:160]}"
          + (f" | support missing {g['missing_support']}" if g and g["missing_support"] else ""))
hous = DEV / "test" / "GX011434"
info = fidelity.eval_objects(hous)
g = fidelity.object_gate(info, fidelity.scene_entities(hous), None)
check(g["fail"] and [r["object"] for r in g["rigid_as_soft"]] == ["molded_housing_1"],
      f"GX011434 (NAS rebuild, housing built as rss.sponge SoftSpec): caught rigid-as-soft: {g['why']}")
# a missing object: Video_8bc3521c with one task object taken out of the built scene
tw = TW / "egoinfinity__Video_8bc3521c5a3f__claude"
info = fidelity.eval_objects(Path("/home/rss/rss/sources/egoinfinity__Video_8bc3521c5a3f"), tw)
ents = fidelity.scene_entities(tw)
req = [o["id"] for o in info["objects"] if (o.get("role") or "") != "support"]
victim = next(e for e in ents["entities"] if fidelity.strong_score(req[0], e) > 0)
cut = {"source": "lint.json", "entities": {e: k for e, k in ents["entities"].items()
                                           if fidelity.strong_score(req[0], e) == 0 and not fidelity.weak_match(req[0], e)}}
g = fidelity.object_gate(info, cut, None)
check(g["fail"] and req[0] in g["missing"], f"Video_8bc3521c minus '{victim}' (and its look-alikes): missing {g['missing']}")
# tolerant names: numbering, case, adjectives
syn = {"objects": [{"id": "old_toner_cartridge", "role": "target", "physics_type": "rigid"},
                   {"id": "hang_tag_1", "role": "target", "physics_type": "deformable"},
                   {"id": "hang_tag_2", "role": "target", "physics_type": "deformable"},
                   {"id": "printer", "role": "destination", "physics_type": "articulated"},
                   {"id": "cabinet", "role": "support", "physics_type": "rigid"}], "soft": [], "rigid": []}
g = fidelity.object_gate(syn, {"source": "lint.json", "entities": {"TonerCartridge_Old": "rigid", "HangTag01": "paper",
                                                                    "hang_tag_02": "paper", "laser_printer": "articulated"}})
check(not g["fail"] and g["missing_support"] == ["cabinet"],
      f"tolerant matching (TonerCartridge_Old, HangTag01, laser_printer); a missing support is advisory: {g['why']!r} support {g['missing_support']}")
g = fidelity.object_gate(syn, {"source": "lint.json", "entities": {"toner_cartridge": "soft", "hang_tag_1": "paper",
                                                                    "hang_tag_2": "paper", "printer": "rigid", "printer_paper": "paper"}})
check(g["fail"] and [r["object"] for r in g["rigid_as_soft"]] == ["old_toner_cartridge"],
      f"rigid cartridge built soft is caught; printer vs printer_paper not confused: {g['why']}")
g = fidelity.object_gate(dict(syn, objects=syn["objects"] + [{"id": f"hang_tag_{i}", "role": "target", "physics_type": "deformable"} for i in range(3, 9)]),
                         {"source": "lint.json", "entities": {"old_toner_cartridge": "rigid", "hang_tag_1": "paper",
                                                              "hang_tag_2": "paper", "printer": "rigid"}})
check(g["fail"] and g["count_short"] and g["count_short"][0]["scene_count"] == 2,
      f"8 numbered hang tags in the eval list, 2 in the scene: too few: {g['count_short']}")
g = fidelity.object_gate(syn, {"source": "scene.py", "entities": {"printer": "rigid"}})
check(not g["fail"] and g["missing"], "scene.py fallback names: missing is advisory only")

# ---------------------------------------------------------------- 4. do_job wiring with stubs
print("== do_job wiring (stubbed page, lint and Isaac; real retry.classify, real improve ladder)")
LIVE = runner.LIVE


def stub_ctl(twin, args, env, timeout=600):
    if args[0] == "new":
        t = LIVE / "twins" / args[1]
        t.mkdir(parents=True, exist_ok=True)
        (t / "scene.py").write_text("\n".join(f"x{i} = {i}" for i in range(20)) + "\n")
        (t / "ctl").write_text("")
        return {"ok": True}
    return {"ok": True}


def stub_lint(twin, env, logs, out_path=None):
    specs = json.loads((twin / "fake_specs.json").read_text()) if (twin / "fake_specs.json").exists() else {}
    (twin / "lint.json").write_text(json.dumps({"mode": "live page", "facts": {"specs": specs}}))
    return {"mode": "page", "seconds": 0.1}


def stub_export(twin, out, gpu, logs):
    out.mkdir(parents=True, exist_ok=True)
    (out / "isaac_check.json").write_text(json.dumps({"ok": True, "tolerance": "strict", "n_bodies_measured": 5,
                                                      "n_bodies_over_rest_tol": 0, "max_rest_drift_m": 0.001}))
    return {"isaac_check_ok": True, "export": {"exit": 0}}


runner.ctl_json = stub_ctl
runner.kill_pages = lambda twin: None
runner.final_check = lambda twin, env, port: {"ok": True}
runner.run_lint = stub_lint
runner.isaac_export = stub_export
runner.LOGS.mkdir(parents=True, exist_ok=True)
runner.RESULTS.mkdir(parents=True, exist_ok=True)

PA = (DEV / "test" / "previous_attempts_Video_2bcd.md").read_text()
GOOD = {"printer": {"cls": "ArticulatedSpec"}, "paper_stack": {"cls": "PaperSpec", "mat_cls": "PaperMaterialSpec"},
        "old_toner_cartridge": {"cls": "ObjectSpec"}, "new_toner_cartridge": {"cls": "ObjectSpec"},
        "cabinet": {"cls": "StaticSpec"}}


def job_case(tag, steps, eval_brief=True):
    sid = f"egoinfinity__test_{tag}"
    setup_fake(tag, steps)
    src = runner.SOURCES / sid
    shutil.rmtree(src, ignore_errors=True); src.mkdir(parents=True)
    (src / "clip.mp4").write_bytes(b"")
    if eval_brief:
        (src / "previous_attempts.md").write_text(PA)
    job = {"scene_id": sid, "clip_id": "c", "dataset": "egoinfinity", "family": "f", "material": "flexible",
           "duration_s": 30.0, "work_description": "w"}
    (src / "job.json").write_text(json.dumps(job))
    name = f"{sid}__claude"
    for p in (runner.RESULTS / name, runner.LOGS / name, LIVE / "twins" / name, runner.ATTEMPTS / name):
        shutil.rmtree(p, ignore_errors=True)
    runner.do_job(job, "claude", Path(os.environ["RSS_CLAUDE_KEYS"]), 0, 8999)
    st = json.loads((runner.RESULTS / name / "status.json").read_text())
    return st, fake_log(), runner.RESULTS / name


missing = {k: v for k, v in GOOD.items() if k != "old_toner_cartridge"}
st, calls, res = job_case("missing", [{"compares": 4, "fidelity": ALL_Y, "lint_specs": missing},
                                      {"compares": 1, "fidelity": ALL_Y, "lint_specs": GOOD}])
modes = [a["mode"] for a in st["attempts"]]
v0 = st["attempts"][0]["verdict"]
check(modes == ["build", "repair"] and v0["class"] == "local" and v0.get("failure_category") == "fidelity_objects"
      and "old_toner_cartridge" in v0["fidelity_objects"]["missing"],
      f"missing object: build failed the checklist (local, fidelity_objects) -> repair: {modes} {v0['why'][:120]}")
check(calls[1]["fidelity_repair"] and not calls[1]["isaac_repair"], "the repair got the fidelity repair prompt")
check(st["kept_attempt"] == 1 and st["attempts"][1]["verdict"]["class"] == "pass" and st.get("failure_category") is None
      and not (res / "NEEDS_REVIEW.md").exists() and st["fidelity"]["gated"] and not st["fidelity"]["objects"]["fail"],
      "repair added it: kept the repair, pass, no NEEDS_REVIEW.md")
check(st["attempts"][0]["fidelity_rounds"] == 4 and st["attempts"][0]["fidelity_continuations"] == 0
      and "fidelity_rounds" in st and "fidelity_continuations" in st, "fidelity_rounds / fidelity_continuations recorded")

soft = dict(GOOD, old_toner_cartridge={"cls": "SoftSpec", "mat_cls": "SoftMaterialSpec"})
st, calls, res = job_case("rigidsoft", [{"compares": 4, "fidelity": ALL_Y, "lint_specs": soft}])
modes = [a["mode"] for a in st["attempts"]]
check(modes[:2] == ["build", "fresh"] and st["attempts"][0]["verdict"]["class"] == "scene_wide"
      and st.get("failure_category") == "fidelity_objects",
      f"rigid built soft: scene_wide -> fresh rebuild: {modes}, category {st.get('failure_category')}")
check(any(c["fresh_brief_checklist"] for c in calls[1:]), "the fresh build's brief carries the checklist failure")
nr = (res / "NEEDS_REVIEW.md")
check(nr.exists() and st.get("needs_review"), "every attempt failed the checklist: NEEDS_REVIEW.md written, status needs_review")
if nr.exists():
    print("   " + nr.read_text().splitlines()[4][:200])

st, calls, res = job_case("early", [{"compares": 1, "lint_specs": GOOD}, {"compares": 3, "fidelity": ALL_Y, "lint_specs": GOOD}])
check(st["attempts"][0]["fidelity_continuations"] == 1 and st["fidelity_continuations"] == 1
      and [r["kind"] for r in st["agent_runs"]] == ["first", "fidelity_continuation"]
      and st["attempts"][0]["verdict"]["class"] == "pass",
      "do_job: early exit continued once, then passed; status records it")

st, calls, res = job_case("noneval", [{"compares": 4, "fidelity": ONE_N, "lint_specs": {"thing": {"cls": "SoftSpec"}}},
                                      {"compares": 1}], eval_brief=False)
check(st["fidelity"]["gated"] is False and st["fidelity"]["n_rows"] == 2 and st["fidelity"]["unmatched"]
      and st["attempts"][0]["verdict"]["class"] == "pass" and "objects" not in st["fidelity"],
      "non-eval scene: FIDELITY.md table recorded in status.json (advisory), no gate")

print("\nRESULT:", "ALL PASS" if not FAILS else f"{len(FAILS)} FAILED: {FAILS}")
sys.exit(1 if FAILS else 0)
