p="stage_ref.sh"; t=open(p).read(); n0=t
def R(a,b):
    global t
    assert a in t, a; t=t.replace(a,b)
R('''gcloud storage ls $B/ >/dev/null 2>&1 && { echo "REFUSE $s: fixes_staged/$s already exists (another fix); not overwriting"; exit 2; }''',
'''RUN=${REF_RUN:-ref1g}; BUN=${REF_BUNDLE:-acc_bundle}
[ "$STAGE_INTO_EXISTING" = 1 ] || { gcloud storage ls $B/ >/dev/null 2>&1 && { echo "REFUSE $s: fixes_staged/$s exists; set STAGE_INTO_EXISTING=1 only when building on it"; exit 2; }; }''')
R("python3 - $s <<","python3 - $s $RUN $BUN <<")
R('s=sys.argv[1]; log=open(f"{s}/ref1g/l1.log").read()','s,run,bun=sys.argv[1:4]; log=open(f"{s}/{run}/l1.log").read()')
R('md5(f"{s}/acc_bundle/isaac/scene.usda")','md5(f"{s}/{bun}/isaac/scene.usda")')
R("$s/ref1g/level1 $B/results/level1","$s/$RUN/level1 $B/results/level1")
open(p,"w").write(t); print("patched")
