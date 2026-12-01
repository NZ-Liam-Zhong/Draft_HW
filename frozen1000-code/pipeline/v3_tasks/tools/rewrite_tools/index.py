import json,re,collections,os,csv
R='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite'
ad=[l.strip() for l in open(R+'/all_dirs.txt') if l.strip()]
resp=json.load(open(R+'/respell_report.json'))
rows=[];tot=collections.Counter();lab=collections.Counter();NOC=[];NN=[];LEFT=[];EMPTY=[];UNM=[]
needs_c=collections.Counter()
for sid in ad:
    t=json.load(open(f'{R}/v3/{sid}/task.json'))
    core=t['success']['checks'];det=t.get('detail_checks',[]);pr=t.get('level2_checks_v3',[])
    nm=t.get('not_modelled',[])
    L=[re.sub(r'\(.*?\)','',str(x)).strip() for x in nm]
    for l in L: lab[l]+=1
    ms=lambda L:[str(c.get('measure','')) for c in L]
    nn='NEEDS_NAME' in json.dumps([core,det,pr])
    left=[m for m in ms(core) if m.startswith('NEEDS_MEASURE')]
    for m in left: needs_c[m]+=1
    meas=[m for m in ms(core) if not m.startswith('NEEDS_')]
    flags=[]
    if not core: flags.append('CORE_EMPTY'); EMPTY.append(sid)
    elif not meas: flags.append('NO_MEASURABLE_CORE'); UNM.append(sid)
    if not meas: NOC.append(sid)
    if nn: flags.append('NEEDS_NAME'); NN.append(sid)
    if left: flags.append(f'CORE_NEEDS_MEASURE:{len(left)}'); LEFT.append(sid)
    if 'respell_v3' not in t: flags.append('NOT_RESPELLED')
    tot['core']+=len(core);tot['detail']+=len(det);tot['process']+=len(pr)
    rows.append((sid,len(core),len(det),len(pr),';'.join(L),';'.join(flags)))
with open(R+'/v3_index.tsv','w') as f:
    f.write('sid\tn_core\tn_detail\tn_process\tnot_modelled\tflags\n')
    for r in rows: f.write('\t'.join(map(str,r))+'\n')
json.dump({'tot':tot,'lab':lab,'NOC':NOC,'NN':NN,'LEFT':LEFT,'EMPTY':EMPTY,'UNM':UNM,'needs_c':needs_c,'nlab':sum(lab.values())},open(R+'/index_summary.json','w'))
print(tot,sum(lab.values()),len(NOC),len(NN),len(LEFT),len(EMPTY),len(UNM));print(lab.most_common(60));print(needs_c)
