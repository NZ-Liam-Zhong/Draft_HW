import json,sys,re
R='/mnt/nas/Finished_Scenes/Usable_Scenes_1278/egoinfinity__'
def key(c):
    a=c.get('args',{})
    return (c.get('measure'),re.sub(r'\d+','#',str(a.get('a',''))),re.sub(r'\d+','#',str(a.get('b',''))),c.get('op'),c.get('value'),str({k:v for k,v in a.items() if k not in('a','b')}))
for sid in open(sys.argv[1]).read().split():
    d=json.load(open(R+sid+'/twin/task.json'))
    ch=d['success'].get('checks',[])
    print('==',sid[:34],'| INS:',d['instruction'])
    groups={}
    for i,c in enumerate(ch):
        groups.setdefault(key(c),[]).append(i)
    for k,ix in groups.items():
        c=ch[ix[0]];a=c.get('args',{})
        extra=k[5] if k[5]!='{}' else ''
        nm=str(a.get('a',''))+(','+str(a['b']) if 'b' in a else '')
        print(' ',('%s'%ix[0] if len(ix)==1 else '%d-%d x%d'%(ix[0],ix[-1],len(ix))),c.get('measure'),nm,c.get('op'),c.get('value'),extra[:60])
