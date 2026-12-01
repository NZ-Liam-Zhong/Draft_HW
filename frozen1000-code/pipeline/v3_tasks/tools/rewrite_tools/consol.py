import json,re,collections,sys,os
R='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite'
S=json.load(open(R+'/index_summary.json'));lint=json.load(open(sys.argv[1]));lint_v3=json.load(open(sys.argv[2]))
resp=json.load(open(R+'/respell_report.json'))
def kind(l):
    l=l.lower()
    for k,ws in [('power/charging/sound state',['power','charg','sleep','timer','sound']),('wipe/clean',['wipe','brush_clean','untangle']),('seal/zip',['seal','zip']),('fold/flap/roll/tuck',['fold','flap','roll','tuck','box_close']),('wrap',['wrap']),('tension/band/string',['tension','band','string']),('adhesion/peel',['adhes','peel']),('marking/stamping',['marking','stamp']),('machining/weighing/inspect',['bore','weigh','inspect'])]:
        if any(w in l for w in ws): return k
    return 'other'
kc=collections.Counter()
for l,n in S['lab'].items(): kc[kind(l)]+=n
nres=sum(1 for v in resp.values() for _ in v['notes'])
left=collections.Counter(); 
for v in resp.values():
    for w,m,e in v['left']: left[(w,m)]+=1
# attention sections
att=[]
for b in ['00','00_fix','01','02','03','04','05','06','07','08','09']:
    t=open(f'{R}/reports/rw_batch_{b}.md').read().split('\n');o=[];p=False
    for ln in t:
        if re.search(r'attention|human look',ln,re.I) and not p: p=True; continue
        if p and re.match(r'\*\*(Output|Paths|Files|Disclosure)|^Files are|^\*\*Disclosure|^Output',ln): break
        if p and ln.strip(): o.append(ln)
    att.append((b,o))
def sidl(L): return '\n'.join(f'- {s}' for s in L)
cnt=lambda k:S['tot'][k]
LEFTS=', '.join(k[0]+':'+k[1].replace('NEEDS_MEASURE:','')+' '+str(v) for k,v in left.most_common())
md=f"""# CONSOLIDATED v3 rewrite (frozen-1000)

Outputs: `rewrite/out/<sid>/task.json` (untouched, 1000/1000; 95 egoinfinity scenes are stored under the bare hash dir), respelled: `rewrite/v3/<sid>/task.json` (named by the all_dirs sid), index `rewrite/v3_index.tsv`.

## Totals (1000 scenes)
- CORE {cnt('core')}, DETAIL {cnt('detail')}, PROCESS {cnt('process')} checks.
- not-modelled labels: {S['nlab']} total, by kind: {', '.join(f'{k} {v}' for k,v in kc.most_common())}.
- Raw label counts: {', '.join(f'{k} {v}' for k,v in sorted(S['lab'].items(), key=lambda x:-x[1])[:25])} (+ tail in v3_index.tsv).

## Lint (rewrite/tools/lint.py)
Checks: valid JSON, every check has a measure, no history measure in CORE (ever_state, sequence, joint_cycles, one_at_a_time, held_*, tool/wipe/contact, hands_clear, speed), names exist as text in the scene's twin/task.json, twin/scene.py, isaac/manifest.json (doab/task_rss.json if present); NEEDS_* placeholders skipped; free-text args skipped.
- out/ (as written by the batches): {json.dumps({k:len(v) for k,v in lint.items()})}
- v3/ (after respell): {json.dumps({k:len(v) for k,v in lint_v3.items()})}
- Details in `rewrite/lint_out.json`, `rewrite/lint_v3.json`. Name check is substring-in-text, so it confirms presence, not that it is a prim.
- Coverage: 1000/1000 sids in all_dirs.txt have an output.

## Respell (respell_v3.py + rewrite/tools/respell_all.py)
respell_v3.py handles only count{{group,sub_check}}, apart, side_of, on, joint_closed. The batches wrote ~40 different count arg shapes, so tools/respell_all.py first normalises the unambiguous shapes (items/within, of/members/target, items/region, group/inside, group/on, sub_check str or dict, state -> mechanism_state, near/max_dist -> distance) into respell_v3's input form, then calls it. Count with `fraction: true` becomes measure `fraction`. Interim/permutation-tolerant side fields are dropped when the count is respelled (the originals stay in out/).
- Respelled: {nres and 'see respell_report.json'}; scenes with at least one un-respelled CORE/DETAIL check: {sum(1 for v in resp.values() if v['left'])}.
- Not respelled (left as NEEDS_MEASURE, count of checks): {LEFTS}.
- Main causes of left `count`: per-pair containment (pairs), region lists / "any of" targets / ranges as target, extra clauses (upright_min, one_per_*, tilt), sub_check string forms the parser rejects. mated_pose (58) has no v3 measure.
- Level2 (PROCESS) NEEDS_MEASURE:* are not measured by the grader; respell_v3.py does not touch them.

## Rule (f) fix
EM1-1358: CORE `on(dustpan, marble_table)` moved to DETAIL (holds at start); its count hand-respelled to `count prefix tissue_ n_items 3, containment(dustpan_inside) >= 0.8` (soft point share). Only v3/ changed.

## Lists
- NO_CORE / no measurable CORE after respell ({len(S['NOC'])}; incl. {len(S['EMPTY'])} with zero CORE checks): see v3_index.tsv flags `CORE_EMPTY` / `NO_MEASURABLE_CORE`.
- CORE empty after respelling ({len(S['EMPTY'])}):
{sidl(S['EMPTY'])}
- CORE with only unrespelled NEEDS_MEASURE checks ({len(S['UNM'])}): flag NO_MEASURABLE_CORE in v3_index.tsv.
- NEEDS_NAME scenes ({len(S['NN'])}):
{sidl(S['NN'])}
- Scenes with leftover CORE NEEDS_MEASURE ({len(S['LEFT'])}): flag `CORE_NEEDS_MEASURE:n` in v3_index.tsv.

## Scenes flagged for human attention (verbatim from the batch reports; ids are the reports' truncations)
"""
for b,o in att: md+=f'\n### batch {b}\n'+'\n'.join(o)+'\n'
open(R+'/CONSOLIDATED.md','w').write(md)
