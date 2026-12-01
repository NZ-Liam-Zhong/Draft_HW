import sys
p=sys.argv[1]; L=open(p).read().split("\n")
i=[k for k,l in enumerate(L) if "worst item" in l][0]
L[i]='''            raise RuntimeError(f"{bag}: tent only {tmin*1000:.2f} mm clear of the items (need {need*1000:.2f}); worst item {res['layers'][bag]['start_min_top_film_item_distance_m'][1]}; layers {json.dumps(res['layers'], default=str)[:3000]}; items {json.dumps(item_shift, default=str)[:2000]}")'''
open(p,"w").write("\n".join(L))
