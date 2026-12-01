"""toolkit_suspect: DOABILITY_L1.md says the toolkit ignores / cannot measure an argument, or names doab_eval as the cause."""
import re, subprocess
B = "gs://rss-frozen1000-sync/from_gcp/doability_level1"
PATS = [r"doab_eval",
        r"toolkit[^.\n]{0,160}\b(ignor\w*|cannot|can't|can ?not|does not|doesn't|unable|not support\w*|unsupported|bug\w*|drops?|disregard\w*)",
        r"\b(ignor\w*|disregard\w*|not support\w*|unsupported)\b[^.\n]{0,80}\b(argument|arg|landmark|point_a|point_b|parameter|field)s?\b",
        r"\b(cannot|can't|can ?not) (be )?measured?\b[^.\n]{0,80}\b(as written|toolkit|evaluator)"]
RX = re.compile("|".join(f"(?:{p})" for p in PATS), re.I)
def fetch(sid):
    r = subprocess.run(["timeout", "90", "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "rss-fix-l4d.asia-southeast1-c.domino-514406", f"gcloud storage cat {B}/{sid}/doability/DOABILITY_L1.md"], capture_output=True, text=True)  # laptop auth expired: via l4d
    return r.stdout if r.returncode == 0 else ""
def suspect(text):
    m = RX.search(text)
    if not m: return 0, ""
    s = max(text.rfind(". ", 0, m.start()), text.rfind("\n\n", 0, m.start())) + 1; e = text.find(". ", m.end())
    return 1, " ".join(text[s:e if e > 0 else m.end() + 100].split())[:220]
