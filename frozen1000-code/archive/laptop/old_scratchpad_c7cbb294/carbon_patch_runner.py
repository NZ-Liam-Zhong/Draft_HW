import sys, shutil
p = sys.argv[1]; s = open(p).read(); shutil.copy(p, p + ".bak_carbon")
a = 'cmd = ["gemini", "-m", "gemini-4-argon",'
b = 'cmd = ["gemini", "-m", os.environ.get("RSS_GEMINI_MODEL", "gemini-4-argon"),'
assert s.count(a) == 1; s = s.replace(a, b)
a = '"model": "gemini-4-argon (thinking MEDIUM)" if agent == "gemini"'
b = '"model": os.environ.get("RSS_GEMINI_MODEL", "gemini-4-argon (thinking MEDIUM)") if agent == "gemini"'
assert s.count(a) == 1; s = s.replace(a, b)
a = 'GEMINI_SHELL = ["./ctl", "date", "ls", "cat", "head", "tail", "wc", "grep", "find", "pwd", "file"]'
b = ('GEMINI_SHELL = ["./ctl", "date", "ls", "cat", "head", "tail", "wc", "grep", "find", "pwd", "file",\n'
     '                "~/rss/runner/lint_scene.sh", "~/rss/runner/isaac_try_c.sh", "/home/shadeform/rss/runner/lint_scene.sh",\n'
     '                "/home/shadeform/rss/runner/isaac_try_c.sh", "bash ~/rss/runner/", "python3"]  # carbon test: linter + Isaac try')
assert s.count(a) == 1; s = s.replace(a, b)
if "\nimport os" not in s and "import os," not in s:
    s = s.replace("import json", "import json, os", 1)
open(p, "w").write(s); print("runner patched")
