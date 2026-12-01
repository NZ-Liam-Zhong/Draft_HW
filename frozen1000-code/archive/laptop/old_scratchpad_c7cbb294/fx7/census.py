import json, re, os, sys, glob
root = os.path.expanduser("~/rss/fixes/f7/census/s")
W = re.compile(r"\b(fold\w*|flap\w*|crease\w*|unfold\w*|origami|bend\w*|tuck\w*)\b", re.I)
rows = []
for d in sorted(glob.glob(root + "/*")):
    sp, tp = d + "/scene.py", d + "/task.json"
    if not (os.path.exists(sp) and os.path.exists(tp)): continue
    src = open(sp).read()
    if not re.search(r"rss\.paper\(|PaperSpec\(", src): continue
    try: t = json.load(open(tp))
    except Exception: continue
    papers = [o["name"] for o in t.get("objects", []) if str(o.get("material", "")).lower() in ("paper", "cardboard")]
    text = " ".join([t.get("instruction", "")] + [p.get("action", "") + " " + p.get("description", "") for p in t.get("phases", [])])
    words = sorted(set(m.lower() for m in W.findall(text)))
    goal = json.dumps([t.get("final_state"), t.get("success")])
    goal_paper = [p for p in papers if p in goal]
    card = "CARDBOARD" in src or "carton" in src.lower() or "box" in " ".join(papers).lower()
    zrF = "zero_rest_angle=False" in src.replace(" ", "")
    rows.append(dict(sid=os.path.basename(d), papers=papers, goal_papers=goal_paper, fold_words=words, cardboard=card, zrF=zrF))
fold = [r for r in rows if r["fold_words"] and r["goal_papers"]]
print("paper scenes", len(rows), "| fold words + paper in goal", len(fold), "| of which cardboard", sum(r["cardboard"] for r in fold))
json.dump(rows, open(os.path.expanduser("~/rss/fixes/f7/census/paper_rows.json"), "w"), indent=0)
for r in fold: print(r["sid"], r["goal_papers"], r["fold_words"], "card" if r["cardboard"] else "", "zrF" if r["zrF"] else "")
