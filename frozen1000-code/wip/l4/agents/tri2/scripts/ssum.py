import json,sys
for p in sys.argv[1:]:
    try: r=json.load(open(p))
    except Exception as e: print(p,'NO START'); continue
    rows=r.get('checks') or []
    bad=[(c['check']['measure'],c.get('value'),c['check'].get('holds_at_start')) for c in rows if c.get('agrees_with_holds_at_start') is False]
    print(p.split('/runs/')[-1][:70],'stable',r.get('stable'),'n',len(rows),'disagree',bad[:4],'unmeas',len(r.get('unmeasurable') or []))
