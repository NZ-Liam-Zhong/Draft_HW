import json,sys
B=("packaged_01","packaged_02","packaged_03","packaged_pile")
for t in sys.argv[1:]:
    try: r=json.load(open(t+".json"))
    except Exception as e: print(t,"missing"); continue
    last=r["rows"][-1]; b=last["bodies"]
    bot=[b[k]["dxy_mm"] for k in B]; botv=[b[k]["v_mps"]*1e3 for k in B]
    up=[v["dxy_mm"] for k,v in b.items() if k not in B]; upv=[v["v_mps"]*1e3 for k,v in b.items() if k not in B]
    st=last.get("sticks"); nb=sum(x["bonds"] for x in st.values()) if st else "-"
    fin=all(v["finite"] for v in b.values()); tilt=max(v["tilt_deg"] for v in b.values())
    print(f"{t:10s} t={last['t']} bottom4 slide mm max {max(bot):7.1f} mean {sum(bot)/4:6.1f} speed mm/s max {max(botv):5.1f} | upper16 slide mean {sum(up)/len(up):6.1f} max {max(up):6.1f} speed max {max(upv):5.1f} | bonds {nb} maxtilt {tilt:.1f} finite {fin}")
