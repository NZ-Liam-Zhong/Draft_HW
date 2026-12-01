import sys, math, numpy as np
sys.argv=["x","planner_lib.py"]; exec(open("harness.py").read().split("for k, P in S.items():")[0])
P = S["cube44"]; G["local_points"] = lambda n: P
c = G["grasp_candidates"]("cube44")
for x in c[:16:2]:
    q = x["q"]; R = G["Rm"](q); xg, yg, zg = R[:,0], R[:,1], R[:,2]
    u, v, w = P@xg, P@yg, P@zg
    t = np.array(x["tcp"]); uc, vc, tz = t@xg, t@yg, t@zg
    band = np.abs(u-uc) < 0.015; S_ = band & (w > tz-0.017); inpad = S_ & (np.abs(v-vc) <= x["width"]/2+1e-4) & (w < tz+0.041)
    v0, v1 = vc-x["width"]/2, vc+x["width"]/2
    print(x["kind"], x["yaw"], round(x["width"],3), "tcp", np.round(t,3), "n", inpad.sum(), "depth", x["depth"])
    for side in (v[inpad]-v0 < 0.03, v1-v[inpad] < 0.03):
        fu, fw, fv = u[inpad][side], w[inpad][side], v[inpad][side]
        print("   side n", len(fv), "u-range %.3f w-range %.3f v-range %.3f" % (np.ptp(fu), np.ptp(fw), np.ptp(fv)) if len(fv) else "")
print("----fit")
x = c[0]; q = x["q"]; R = G["Rm"](q); xg, yg, zg = R[:,0], R[:,1], R[:,2]
u, v, w = P@xg, P@yg, P@zg
t = np.array(x["tcp"]); uc, vc, tz = t@xg, t@yg, t@zg
band = np.abs(u-uc) < 0.015; S_ = band & (w > tz-0.017); inpad = S_ & (np.abs(v-vc) <= x["width"]/2+1e-4) & (w < tz+0.041)
v0, v1 = vc-x["width"]/2, vc+x["width"]/2
for side in (v[inpad]-v0 < 0.03, v1-v[inpad] < 0.03):
    fu, fw, fv = u[inpad][side], w[inpad][side], v[inpad][side]
    print(np.round(np.c_[fu-uc, fw-tz, fv-v0], 4))
