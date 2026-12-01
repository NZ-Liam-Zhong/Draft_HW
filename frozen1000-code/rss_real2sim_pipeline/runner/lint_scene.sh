#!/bin/bash
# lint_scene.sh [--build | --static]: run from your twin folder. Lints the scene on the live page (a few seconds) and
# prints each finding with the objects, the measured number and the fix; writes lint.json. Advisory: exits 0.
here=$(cd "$(dirname "$0")" && pwd -P)
py=""
for c in "${RSS_PY:-}" "$PWD/../../../../.venv/bin/python"; do [ -n "$c" ] && [ -x "$c" ] && py=$c && break; done
[ -n "$py" ] || py=python3
repo=$(cd "$PWD/../../../.." 2>/dev/null && pwd -P)
PYTHONPATH="$repo${PYTHONPATH:+:$PYTHONPATH}" PXR_WORK_THREAD_LIMIT=1 "$py" "$here/lint_scene.py" "$@" || true
exit 0
