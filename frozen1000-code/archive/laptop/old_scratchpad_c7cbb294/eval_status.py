"""Label every eval_N scene folder with BENCHMARK_STATUS.json and write eval_N/BENCHMARK_STATUS.csv + a README at
Finished_Scenes/eval_BENCHMARK_STATUS.txt (user request 2026-11-06). Only ADDS files; nothing existing is changed."""
import json, os, csv, time, sys
F = "/mnt/nas/Finished_Scenes/"; NOW = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
DRY = "--write" not in sys.argv
rebuild = set(l.strip().replace("egoinfinity__", "") for l in open(
    "/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/eval_rebuild_ids.txt") if l.strip())
def J(p):
    try: return json.load(open(p))
    except Exception: return None
tot = {}
for ev in ("eval_1", "eval_2", "eval_3", "eval_4"):
    rows = []
    for s in sorted(os.listdir(F + ev)):
        d = F + ev + "/" + s
        if not os.path.isdir(d): continue
        nq = J(d + "/native_qualification.json"); m = J(d + "/original/package_manifest.json") or {}
        res = J(d + "/result.json") or {}; rv = J(d + "/review.json") or {}
        h = res.get("history") or []
        conv = [x for x in h if isinstance(x, dict) and x.get("step") == "deformable_conversion"]
        fb = [x for x in h if isinstance(x, dict) and x.get("step") == "rigid_fallback"]
        all_rigid = any(x.get("result") == "rigid_fallback" for x in conv)
        soft = "all soft parts made rigid" if all_rigid else ("some soft parts made rigid" if fb else ("soft parts kept" if conv else "no soft parts"))
        if nq is not None:
            fmt = "native (requalified)"
            st, why = ("ready", "natively requalified: native_qualification.json qualified=true") if nq.get("qualified") \
                else ("not_ready", "native_qualification.json qualified=false")
            soft = "see native package"
        elif m:
            fmt = "packaged (older format)"
            bv = m.get("benchmark_physics_valid")
            if bv is True:
                st, why = "ready", "package_manifest.json benchmark_physics_valid=true" + (" (requalified)" if m.get("requalified_at") else "")
            else:
                st = "not_ready"
                why = f"package_manifest.json benchmark_physics_valid={bv}; never requalified" if not m.get("requalified_at") else f"benchmark_physics_valid={bv}"
                if soft != "no soft parts" and soft != "soft parts kept":
                    why += f"; {soft} by the packager (the review.json stability pass does NOT make it benchmark-ready)"
        else:
            fmt, st, why = "incomplete", "incomplete", "no package_manifest.json and no native_qualification.json"
        rss = ""; orig_st = None; rstate = None; rpath = None
        if s in rebuild:
            rss = f"queued for an RSS rebuild with real soft bodies (Finished_Scenes/rss/egoinfinity__{s} when delivered)"
            rd = F + f"rss/egoinfinity__{s}"
            ic = J(rd + "/isaac/isaac_check.json")
            if isinstance(ic, dict) and ic.get("ok") is True:
                # 2026-11-07 (user, no pending-review step): the rebuild replaces the eval scene when it passed Isaac
                # and has no NEEDS_REVIEW.md (written by a hand review, or by the runner when the rebuild failed its
                # eval object checklist). No ACCEPTED.md is needed.
                nr = os.path.exists(rd + "/NEEDS_REVIEW.md")
                rss = rd.replace(F, "Finished_Scenes/")
                if not nr:
                    orig_st, st = st, "replaced_by_rss"
                    rstate, rpath = "replaced", None
                    why = f"rebuilt by RSS with real soft bodies and passed Isaac ({rss}); use that scene instead. Original: {why}"
                else:
                    rstate = "needs_review"
                    rpath = rss + "/NEEDS_REVIEW.md"
                    why += f"; an RSS rebuild ({rss}) passed Isaac but is marked NEEDS_REVIEW (see NEEDS_REVIEW.md), so it does not replace this scene"
        rec = {"id": s, "status": st, "reason": why, "format": fmt, "soft_objects": soft, "original_status": orig_st,
               "review_json_measured_physics_passed": rv.get("measured_physics_passed"),
               "rss_rebuild": rss or None, "rss_rebuild_state": rstate, "rss_rebuild_review_path": rpath, "labelled_at": NOW,
               "rule": "ready = native requalification qualified=true, or package_manifest benchmark_physics_valid=true; "
                       "anything else is not_ready. review.json alone never makes a scene ready."}
        rows.append(rec)
        if not DRY:
            json.dump(rec, open(d + "/BENCHMARK_STATUS.json", "w"), indent=1)
    if not DRY:
        with open(F + ev + "/BENCHMARK_STATUS.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["id", "status", "original_status", "reason", "format", "soft_objects",
                                              "review_json_measured_physics_passed", "rss_rebuild", "rss_rebuild_state",
                                              "rss_rebuild_review_path", "labelled_at", "rule"])
            w.writeheader(); w.writerows(rows)
    for r in rows: tot[(ev, r["status"])] = tot.get((ev, r["status"]), 0) + 1
print(json.dumps({f"{k[0]} {k[1]}": v for k, v in sorted(tot.items())}, indent=0))
if not DRY:
    open(F + "eval_BENCHMARK_STATUS.txt", "w").write(f"""EVAL COHORTS: WHICH SCENES ARE BENCHMARK-READY (labelled {NOW})

Every scene folder in eval_1 .. eval_4 has a BENCHMARK_STATUS.json, and each cohort has BENCHMARK_STATUS.csv.
Read those instead of guessing from the other files.

status:
  ready       native requalification passed (native_qualification.json qualified=true),
              or the packager certified it (original/package_manifest.json benchmark_physics_valid=true)
  not_ready   anything else. Most of these never went through requalification, and the packager made their soft
              parts (paper, sheets, tags, bags) rigid. review.json "measured_physics_passed" is only a stability
              check; it does NOT make a scene benchmark-ready.
  incomplete  the package is missing its manifest/qualification files.
  replaced_by_rss  rebuilt by the RSS pipeline with real soft bodies, the rebuild passed Isaac and has no
              NEEDS_REVIEW.md in its folder: use Finished_Scenes/rss/egoinfinity__<id> (rss_rebuild names it) instead;
              original_status is the old label.

rss_rebuild_state: "replaced" goes with status replaced_by_rss. "needs_review" means an RSS rebuild exists and passed
  Isaac but is marked NEEDS_REVIEW.md (a hand review found e.g. a rigid object built soft or shapes that do not match
  the video, or the runner's eval object checklist failed), so it is NOT a replacement; the eval scene keeps its own
  status. rss_rebuild_review_path points at the NEEDS_REVIEW.md.

rss_rebuild: not_ready soft-object scenes are being rebuilt by the RSS pipeline with real soft bodies; when delivered
they appear as Finished_Scenes/rss/egoinfinity__<id> (that folder's isaac/isaac_check.json is its Isaac result).
""")
