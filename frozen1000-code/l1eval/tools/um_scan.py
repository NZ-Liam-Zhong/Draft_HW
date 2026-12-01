"""Static unmodelled-mechanism scan for eval packages (no simulation). Usage: python um_scan.py SID... -> JSON lines.
Pulls gs://.../to_gcp/doability/SID to ~/rss/l1eval/um/SID, runs the unmodified convert_eval.py (pxr only) into a
scratch dir, then lists voter-only predicates (task_definition voter_checked_clauses) and predicates the converter
could not measure (deformable argument), the same way el1job.py fills unmodelled_mechanisms."""
import json, os, subprocess, sys
from pathlib import Path
W = Path.home() / "rss" / "l1eval"; ISAAC = str(Path.home() / "rss" / "isaac" / "bin" / "python")
for sid in sys.argv[1:]:
    pkg = W / "um" / sid; out = W / "um_out" / sid; out.mkdir(parents=True, exist_ok=True)
    o = {"scene": sid}
    try:
        subprocess.run(["gcloud", "storage", "rsync", "-r", f"gs://rss-frozen1000-sync/to_gcp/doability/{sid}", str(pkg)], capture_output=True, timeout=600)
        d = json.loads((pkg / "task_definition.json").read_text()); sc = d.get("success_conditions", {}) or {}
        voter = sorted({c.get("predicate") for c in sc.get("voter_checked_clauses", []) or [] if c.get("predicate")})
        r = subprocess.run([ISAAC, str(W / "tools" / "convert_eval.py"), str(pkg), str(out)], capture_output=True, text=True, timeout=900,
                           env=dict(os.environ, OMNI_KIT_ACCEPT_EULA="YES"))
        t = json.loads((out / "task_rss.json").read_text()) if (out / "task_rss.json").exists() else None
        deform = sorted({x.split("(")[0] for x in (t or {}).get("not_converted", []) if "deformable argument" in x})
        um = [f"voter:{v}" for v in voter] + [f"deformable:{x}" for x in deform]
        o.update(unmodelled_mechanisms=" ".join(um) or "none", n_numeric_checks=len(t["success"]["checks"]) if t else "",
                 convert_ok=t is not None, convert_err="" if t else (r.stdout + r.stderr)[-300:])
    except Exception as e:
        o.update(error=repr(e)[:300])
    print("UM" + json.dumps(o), flush=True)
