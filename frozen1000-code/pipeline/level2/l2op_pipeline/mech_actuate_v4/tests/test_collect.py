#!/usr/bin/env python3
"""unit test for mact_collect.combine (no gsutil / Isaac). run: python3 -I tests/test_collect.py <dir of mact_collect.py>"""
import sys, importlib.util
spec = importlib.util.spec_from_file_location("mc", sys.argv[1] + "/mact_collect.py"); mc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mc)
C = mc.combine
assert C({"start": "WORKS", "goal": "WORKS"}) == ("WORKS", "")
assert C({"start": "WORKS", "goal": "NO_CHANGE"}) == ("WORKS", "blocked in goal")
assert C({"start": "BREAKS", "goal": "DOESNT_HOLD"})[0] == "BREAKS"
assert C({"start": "WORKS", "goal": "DOESNT_HOLD"})[0] == "DOESNT_HOLD"
assert C({"start": "NOT_ACTUATABLE", "goal": "NO_CHANGE"})[0] == "NO_CHANGE"
assert C({"start": "NOT_ACTUATABLE"})[0] == "NOT_ACTUATABLE"
assert C({})[0] == "NOT_RUN"
print("OK")
assert C({"start": "NOT_RUN", "goal": "WORKS"}) == ("WORKS", "")
assert C({"start": "NOT_RUN", "goal": "NOT_RUN"})[0] == "NOT_RUN"
# toolkit separation: same scene on two toolkits -> two row sets, never merged (fake gsutil)
import os, tempfile
T1, T2 = "a" * 32, "b" * 32
FS = {"mact_s1_aaaaaa_x": (f"# mact_s1_aaaaaa_x DONE\nhost h  2026-11-17T10:00:00Z  toolkit l2tk_{T1}\n", "s1\tm1\tsnap\tstart\tWORKS\n"),
      "mact_s1_bbbbbb_x": (f"# mact_s1_bbbbbb_x DONE\nhost h  2026-11-17T11:00:00Z  toolkit l2tk_{T2}\n", "s1\tm1\tsnap\tstart\tBREAKS\n")}
def fake(cmd):
    if cmd.startswith("gsutil ls"):
        return 0, "\n".join(f"{mc.B}/{j}/" for j in FS)
    j, f = cmd.split()[-1].rsplit("/", 2)[-2:]
    return 0, FS[j][0 if f == "RESULT.md" else 1]
mc.sh = fake
out = tempfile.mktemp(suffix=".tsv")
for extra, want in (([], {(T1, "WORKS"), (T2, "BREAKS")}), (["--toolkit", "bb"], {(T2, "BREAKS")})):
    sys.argv = ["mact_collect.py", "--out", out] + extra
    mc.main()
    rows = [l.split("\t") for l in open(out).read().splitlines()[1:]]
    assert {(r[0], r[6]) for r in rows} == want, rows
os.unlink(out)
print("OK toolkit separation")
