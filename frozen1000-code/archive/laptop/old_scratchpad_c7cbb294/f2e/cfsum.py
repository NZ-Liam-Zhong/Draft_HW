import json, sys
r = json.load(open(sys.argv[1]))
print(" ".join("%s:%d>%d v%.1f>%.1f g%d sw%s" % (b[13:17], x["pieces_before"], x["pieces_after"], x["hull_volume_sum_before_cm3"], x["hull_volume_sum_after_cm3"], x["guard_points"], x["max_swallow_depth_mm"]) for b, x in r["bodies"].items()))
