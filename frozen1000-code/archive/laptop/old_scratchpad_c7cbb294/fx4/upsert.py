"""upsert.py CSV KEYCOL JSONROW: replace the row whose KEYCOL matches (or append), under flock ~/Desktop/.<csv>.lock"""
import csv,fcntl,json,os,sys,tempfile
p=os.path.expanduser(sys.argv[1]); key=sys.argv[2]; row=json.loads(sys.argv[3])
lock=os.path.join(os.path.dirname(p),'.'+os.path.basename(p)+'.lock')
with open(lock,'a') as lk:
    fcntl.flock(lk,fcntl.LOCK_EX)
    with open(p,newline='') as f: rd=csv.DictReader(f); fields=rd.fieldnames; rows=list(rd)
    for k in row:
        if k not in fields: sys.exit(f"unknown column {k}")
    hit=[r for r in rows if r[key]==row[key]]
    if hit: hit[0].update(row)
    else: rows.append({k:row.get(k,'') for k in fields})
    fd,tmp=tempfile.mkstemp(dir=os.path.dirname(p),prefix='.'+os.path.basename(p)+'.')
    with os.fdopen(fd,'w',newline='') as f: w=csv.DictWriter(f,fields); w.writeheader(); w.writerows(rows)
    os.chmod(tmp, os.stat(p).st_mode & 0o777); os.replace(tmp,p); print('updated' if hit else 'appended', row[key])
