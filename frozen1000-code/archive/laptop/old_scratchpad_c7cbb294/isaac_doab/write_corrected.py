"""write_corrected.py <sid> <new level1_result.json> <reason>: corrected.json + the new run, to the bucket.

Writes gs://rss-frozen1000-sync/from_gcp/doability_level1/<sid>/corrected.json and uploads the new run's result as
corrected_run/level1_result.json beside it. The original result.json there is not touched."""
import json, os, subprocess, sys, tempfile
sid, run, reason = sys.argv[1], sys.argv[2], sys.argv[3]
TOOLKIT = sys.argv[4] if len(sys.argv) > 4 else "cebcd25e"
W = os.path.expanduser("~/rss/robosimstudio/examples/live/twins")
old_file = f"{W}/{sid}__level1/doability/level1/level1_result.json"
old = json.load(open(old_file)).get("pass") if os.path.exists(old_file) else None
new_r = json.load(open(run))
base = f"gs://rss-frozen1000-sync/from_gcp/doability_level1/{sid}"
run_gs = f"{base}/corrected_run/level1_result.json"
subprocess.run(["gcloud", "storage", "cp", run, run_gs, "-q"], check=True)
out = {"old_verdict": old, "new_verdict": new_r.get("pass"), "toolkit": TOOLKIT, "reason": reason,
       "run_path": run_gs, "run_host_path": f"{os.uname().nodename}:{os.path.abspath(run)}",
       "old_result_host_path": old_file, "new_checks_pass": new_r.get("checks_pass"), "new_stable": new_r.get("stable")}
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh:
    json.dump(out, fh, indent=2)
subprocess.run(["gcloud", "storage", "cp", fh.name, f"{base}/corrected.json", "-q"], check=True)
print(sid, json.dumps({k: out[k] for k in ("old_verdict", "new_verdict")}))
