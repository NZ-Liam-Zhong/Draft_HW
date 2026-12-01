import json,glob,re,collections,sys
for f in sorted(glob.glob(sys.argv[1]+'/*/*.result.json')):
    r=json.load(open(f)); d=str(r.get('detail') or '')
    m=re.search(r"no free spot satisfying (\w+) (\S+) (\S+) \((.*?)\) among (\d+)",d)
    j=f.split('/')[-2]
    print(j[9:], r.get('failure_label') or r.get('status'), (m.group(1)+m.group(2)+m.group(3)+' '+m.group(4)) if m else d[:90].replace('\n',' '))
