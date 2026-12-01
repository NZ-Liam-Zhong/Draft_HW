#!/bin/bash
# Install the level-2 mechanism primitives on this VM:
#   mkdir -p /tmp/prim && gsutil -m cp gs://rss-frozen1000-sync/migrate/primitives/* /tmp/prim/ && bash /tmp/prim/install.sh
# Copies primitives.py into ~/rss/isaac_doab/level2/ and (re)writes the "## Primitives" section of level2/README.md
# and the "## Mechanism primitives (use them)" section of ~/rss/prompt_level2op.md (an older copy of either section
# is replaced; .bak_prim backups). Does NOT touch mech_runtime.py (mech_runtime_thread_fix.diff is for review only).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
L2=~/rss/isaac_doab/level2
[ -d "$L2" ] || { echo "no $L2"; exit 1; }
want=1efcec47c0000000000000000000000
got=$(md5sum $L2/mech_runtime.py | cut -c1-8); want=1efcec47
[ "$got" = "$want" ] || echo "WARNING: mech_runtime.py md5 $got (primitives tested with $want)"
[ -f $L2/primitives.py ] && cp $L2/primitives.py $L2/primitives.py.bak_prim
cmp -s "$HERE/primitives.py" $L2/primitives.py || { cp "$HERE/primitives.py" $L2/.primitives.py.new && mv -f $L2/.primitives.py.new $L2/primitives.py; }
# replace-or-append a markdown section (heading line $2) in file $1 with the contents of $3
put_section() {
  f=$1; head=$2; src=$3
  [ -f "$f" ] || return 0
  cp "$f" "$f.bak_prim"
  python3 - "$f" "$head" "$src" <<'PY'
import sys
f, head, src = sys.argv[1:4]
lines = open(f).read().split("\n")
new = open(src).read().strip("\n").split("\n")
out, i, done = [], 0, False
while i < len(lines):
    if lines[i].strip() == head and not done:
        j = i + 1
        while j < len(lines) and not lines[j].startswith("## "):
            j += 1
        out += new + [""]
        i, done = j, True
        continue
    out.append(lines[i]); i += 1
if not done:
    while out and out[-1] == "":
        out.pop()
    out += [""] + new + [""]
open(f, "w").write("\n".join(out))
PY
}
put_section $L2/README.md "## Primitives (\`primitives.py\`): tested mechanism steps, call them instead of improvising" "$HERE/readme_section.md"
put_section ~/rss/prompt_level2op.md "## Mechanism primitives (use them)" "$HERE/prompt_snippet.md"
python3 -c "import ast; ast.parse(open('$L2/primitives.py').read())" && echo "installed primitives.py ($(md5sum $L2/primitives.py | cut -c1-8))"
