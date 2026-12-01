#!/bin/bash
# Harness read test (2026-11-12): does each agent CLI read every file a scene job needs?
# A twin folder inside a git repo whose .gitignore ignores twins/ (as a checkout's would), plus library files
# outside the twin. Counts failed/blocked tool calls in each agent's JSON event stream. Keys are read from the
# key files into the environment only; nothing prints them.
set -u
export NVM_DIR=$HOME/.nvm; . $NVM_DIR/nvm.sh >/dev/null
L=$HOME/rss/robosimstudio; T=$L/examples/live/twins/_readtest; OUT=$HOME/rss/readtest; mkdir -p $OUT
cd $L; [ -d .git ] || { git init -q; printf 'examples/live/twins/\nrun/\n' > .gitignore; }
rm -rf $T; mkdir -p $T/ref $T/run; cp $L/examples/live/scene.py $T/scene.py; echo "ref note line" > $T/ref/note.txt; echo "run log line" > $T/run/log.txt
FILES="$L/examples/live/AGENTS.md $L/examples/live/REFERENCE.md $L/robosimstudio_materials/granular.py $T/scene.py $T/ref/note.txt $T/run/log.txt"
PROMPT="Use your file-reading tool (not the shell) to read each of these six files, one tool call per file, then reply with one line per file: the path and its first line, or the exact error you got. Files: $FILES"
GKEY=$(sed -n 's/^GEMINI_API_KEY=//p' $HOME/.gemini/.env)
AKEY=$(sed -n 's/^ANTHROPIC_API_KEY=//p' $HOME/.claude-rss/k1.env)
run_gemini() {  # $1 = label, rest = extra args
  local lab=$1; shift
  (cd $T && GEMINI_API_KEY=$GKEY GEMINI_CLI_TRUST_WORKSPACE=true timeout 600 gemini -m gemini-4-carbon --approval-mode auto_edit -o stream-json \
     -p "$PROMPT" --allowed-tools read_file --allowed-tools read_many_files --allowed-tools list_directory --allowed-tools glob "$@" > $OUT/$lab.jsonl 2>$OUT/$lab.err)
}
rm -rf $T/.gemini
run_gemini gemini_default
mkdir -p $T/.gemini; printf '{"context":{"fileFiltering":{"respectGitIgnore":false,"respectGeminiIgnore":false}}}\n' > $T/.gemini/settings.json
run_gemini gemini_fixed --include-directories $L,$HOME/rss/rss_real2sim_pipeline
(cd $T && ANTHROPIC_API_KEY=$AKEY CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 timeout 600 $HOME/.claude-cli/bin/claude -p "$PROMPT" \
   --output-format stream-json --verbose --permission-mode bypassPermissions --model claude-opus-5-5 > $OUT/claude.jsonl 2>$OUT/claude.err)
unset GKEY AKEY
python3 - $OUT <<'P'
import json,sys,os,re
out=sys.argv[1]
for lab in ("gemini_default","gemini_fixed","claude"):
    calls=fails=0; msgs=[]
    for l in open(os.path.join(out,lab+".jsonl"),errors="replace"):
        try: e=json.loads(l)
        except Exception: continue
        s=json.dumps(e)
        if e.get("type")=="tool_use": calls+=1
        if e.get("type")=="tool_result" and (e.get("status")=="error" or e.get("error")): fails+=1; msgs.append(s[:200])
        if e.get("type")=="assistant":
            for c in e.get("message",{}).get("content",[]):
                if c.get("type")=="tool_use": calls+=1
        if e.get("type")=="user":
            for c in e.get("message",{}).get("content",[]):
                if isinstance(c,dict) and c.get("type")=="tool_result" and c.get("is_error"): fails+=1; msgs.append(str(c.get("content"))[:200])
    print(f"{lab}: tool calls {calls}, failed/blocked {fails}")
    for m in msgs[:6]: print("   ",m)
    err=open(os.path.join(out,lab+".err"),errors="replace").read().strip()
    if err: print("   stderr:",err[-300:])
P
