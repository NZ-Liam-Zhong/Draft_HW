import json,os,shutil,math
os.chdir(os.path.expanduser("~/rss/fixes6/GX011579")); shutil.copy("pkg/doab/task_rss.json","task_rss.orig.json")
t=json.load(open("task_rss.orig.json")); ch=t["success"]["checks"]
for i in (4,5,6): assert ch[i]["predicate"]=="aligned_with_guide" and ch[i]["args"]["a"]=="/World/asset_0004/authored/base_link"
assert ch[4]["value"]==-0.0351 and ch[5]["value"]==-0.0306 and ch[6]["args"]["local_axis"]==[0,1,0]
HW=0.0250
ch[4]["value"]=round(-(HW+0.003),4); ch[5]["value"]=round(-(HW-0.0015),4)
n=math.hypot(0.0600,0.9982); ch[6]["args"]["local_axis"]=[round(0.0600/n,4),round(0.9982/n,4),0.0]
note=("fixer6 2026-11-14 minor tweak (conversion geometry corrected, intent kept: flush on the rear guide 0..3 mm gap with fixer2's 1.5 mm contact slack, long edge within 3 deg of the guide): "
 "strip_2's collision mesh (asset_0004, 56 pts) is a 240 x 50 mm plate rotated -3.44 deg in its body frame (PCA long axis (0.0600, 0.9982)); "
 "fixer2 used the body-axis box half-width 0.0321 and body y. True half-width 0.0250. Band [-0.0351,-0.0306] -> [-0.0280,-0.0235]; yaw local_axis [0,1,0] -> long edge.")
for i in (4,5,6): ch[i]["fix_fixer6"]=note
json.dump(t,open("task_rss.json","w"),indent=1); print([ch[i]["value"] for i in (4,5,6)],ch[6]["args"]["local_axis"])
