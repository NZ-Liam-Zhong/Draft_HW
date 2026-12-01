import sys, json, types; sys.path.insert(0,'.')
for mn in ('gap_connector','graph_check'): sys.modules[mn]=types.ModuleType(mn)
import author
def facts_of(man, task):
    m=json.load(open(man)); t=json.load(open(task))
    mo={d['name']:{"type":d['type'],"bodies":["/".join(b.split('/')[-2:]) for b in d['bodies']],"initial_state":d.get('initial_state')} for d in m['mechanisms']}
    return {"checks":t['success']['checks'],"mechanisms":mo,"objects":{o['name']:{"kind":"rigid"} for o in t['objects']}}
S='../scenes/'
R='../../res/l2a_mx1_431b52_g1_107afc/root/egoinfinity__0e4b68eb71d54302b98ad51141db9f58__g1/'
cases=[(R+'src/isaac/manifest.json',R+'src/twin/task.json',[0,1,2])]+[(S+s+'/manifest.json',S+s+'/task.json',gs) for s,gs in
 (('egoinfinity__2ae0bd3f338344c886540242f1262e2b',[0,1,2]),('egoinfinity__1f6dace3620f43c8ad486ff72d380197',[0,1]),('caryx__EM1-1129',[0,1,2]))]
for man,task,gs in cases:
    f=facts_of(man,task)
    for k in gs:
        tr,gr=author.template_tries({"kind":"template","checks":[k],"group":k},f)
        print(task.split('/')[-2][:22],k,[[s[0] for s in t] for t in tr][:3], tr[0][0][1])
