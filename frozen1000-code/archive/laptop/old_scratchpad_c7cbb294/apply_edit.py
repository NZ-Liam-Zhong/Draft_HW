"""apply an edit(stage) file to a usda in place (root layer). usage: apply_edit.py scene.usda edit.py"""
import sys
from pxr import Usd
st = Usd.Stage.Open(sys.argv[1]); ns = {}; exec(open(sys.argv[2]).read(), ns); print(ns["edit"](st)); st.GetRootLayer().Save()
