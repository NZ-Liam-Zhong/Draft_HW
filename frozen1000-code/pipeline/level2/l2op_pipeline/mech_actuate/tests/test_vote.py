#!/usr/bin/env python3
"""unit test for mact_vote.majority. run: python3 -I tests/test_vote.py <dir of mact_vote.py>"""
import sys; sys.path.insert(0, sys.argv[1])
from mact_vote import majority as M
assert M(["WORKS"] * 3) == ("WORKS", "WORKS 3/3", False)
assert M(["BREAKS", "WORKS", "BREAKS"]) == ("BREAKS", "BREAKS 2/3, WORKS 1/3", True)
assert M(["WORKS", "WORKS", "BREAKS"]) == ("WORKS", "WORKS 2/3, BREAKS 1/3", True)
assert M(["WORKS", "BREAKS"])[0] == "BREAKS"                 # tie -> more severe
assert M(["WORKS", "DOESNT_HOLD", "BREAKS"])[0] == "BREAKS"  # 3-way tie
assert M(["NO_CHANGE", "WORKS"])[0] == "NO_CHANGE"
print("OK")
