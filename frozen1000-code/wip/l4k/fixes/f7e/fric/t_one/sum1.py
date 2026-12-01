import json,sys
for t in sys.argv[1:]:
    r=json.load(open(t+".json")); 
    for row in (r["rows"][4], r["rows"][-1]):
        b=row["bodies"]["packaged_01"]; st=row.get("sticks")
        print(f"{t:9s} t={row['t']:4} slide {b['dxy_mm']:8.2f} mm  v {b['v_mps']*1e3:7.2f} mm/s dz {b['dz_mm']:6.2f} bonds {sum(x['bonds'] for x in st.values()) if st else '-'}")
