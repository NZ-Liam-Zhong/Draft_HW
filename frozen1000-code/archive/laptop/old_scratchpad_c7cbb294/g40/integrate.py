"""Fold the 40 new gallery renders into renders/ + renders/manifest.csv, build the combined row jpgs (same layout as
overleaf_pkg3 make(): source frame | sim scene, 800x600 cells, 40 px gap; eval rows with no frame get the placeholder),
a contact sheet of all new rows (with ID + task), and ~/Desktop/gallery_missing40_status.csv."""
import csv, json, os, re, shutil, textwrap
from PIL import Image, ImageDraw, ImageFont
S = "/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad"; G = S + "/gallery"; X = S + "/g40"
R = G + "/renders"; OUTE = X + "/out/eval"; OUTR = X + "/out/rss"; COMB = X + "/combined"; os.makedirs(COMB, exist_ok=True)
jobs = [l.rstrip("\n").split("\t") for l in open(X + "/jobs.tsv")]
EVALF = {k: v for k, v in json.load(open(G + "/eval_frames.json")).items() if v.get("frame")}
TASK = {}
for f in ("task_all.json", "task_lines.json"):
    TASK.update({k: v for k, v in json.load(open(os.path.join(G, f))).items() if v and k not in TASK})
CELL = (800, 600); GAP3 = 40
def crop_to(im, size):
    w, h = size; r = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * r)), max(h, round(im.height * r))), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))
def placeholder():
    ph = Image.new("RGB", CELL, (238, 238, 236)); d = ImageDraw.Draw(ph)
    d.rectangle([1, 1, CELL[0] - 2, CELL[1] - 2], outline=(170, 170, 170), width=2)
    f = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf", 34)
    for k, line in enumerate(("source video frame", "not in the eval package")):
        w = d.textlength(line, font=f); d.text(((CELL[0] - w) / 2, CELL[1] / 2 - 40 + k * 46), line, font=f, fill=(110, 110, 110))
    return ph
man = list(csv.reader(open(R + "/manifest.csv"))); head, body = man[0], man[1:]
ids = {s for s, _, _ in jobs}; body = [r for r in body if r[0] not in ids]
relit = [l.strip() for l in open(G + "/relit.txt") if l.strip()]
status, new_rows, tiles = [], [], []
for sid, fmt, path in jobs:
    if fmt == "eval":
        p, q = f"{OUTE}/{sid}.png", f"{OUTE}/{sid}__relit.png"
        if not os.path.exists(q):
            status.append((sid, "n", "Isaac render failed (see render log)")); continue
        shutil.copyfile(q, f"{R}/eval/{sid}__relit.png")
        if os.path.exists(p): shutil.copyfile(p, f"{R}/eval/{sid}.png")
        new_rows.append([sid, "eval", f"{R}/eval/{sid}__relit.png", "eval_relit", "1"])
        if sid not in relit: relit.append(sid)
        scene = crop_to(Image.open(q).convert("RGB"), CELL)
        frame = crop_to(Image.open(EVALF[sid]["frame"]).convert("RGB"), CELL) if sid in EVALF else placeholder()
        note = "" if sid in EVALF else "no traceable source video: placeholder frame"
    else:
        p = f"{OUTR}/{sid}.png"
        if not os.path.exists(p):
            status.append((sid, "n", "RTX compare render failed (see VM log)")); continue
        shutil.copyfile(p, f"{R}/rss/{sid}.png")
        new_rows.append([sid, sid.split("__")[0], f"{R}/rss/{sid}.png", "rendered_rss", "0"])
        im = Image.open(p).convert("RGB")  # compare image: render | first video frame
        scene = crop_to(im.crop((0, 0, im.width // 2, im.height)), CELL)
        frame = crop_to(im.crop((im.width - im.width // 2, 0, im.width, im.height)), CELL); note = ""
    tile = Image.new("RGB", (CELL[0] * 2 + GAP3, CELL[1]), (255, 255, 255))
    tile.paste(frame, (0, 0)); tile.paste(scene, (CELL[0] + GAP3, 0)); tile.save(f"{COMB}/{sid}.jpg", quality=85, optimize=True)
    tiles.append(sid); status.append((sid, "y", note))
with open(R + "/manifest.csv", "w", newline="") as f:
    csv.writer(f).writerows([head] + body + new_rows)
open(G + "/relit.txt", "w").write("\n".join(relit) + "\n")
with open(R + "/overleaf_g40.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["scene_id", "image"]); w.writerows([[r[0], r[2]] for r in new_rows])
with open("/home/test/Desktop/gallery_missing40_status.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["scene", "rendered", "reason_if_not_or_note"]); w.writerows(status)
# contact sheet: one row per scene, combined tile + ID + task (paper row layout)
TW, TH = 820, 300; TXT = 640; fnt = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 15)
cols = 2; rows = (len(tiles) + cols - 1) // cols; CW = TW + TXT + 30
sheet = Image.new("RGB", (cols * CW, rows * (TH + 12) + 12), "white"); d = ImageDraw.Draw(sheet)
for k, sid in enumerate(tiles):
    x, y = (k % cols) * CW + 10, (k // cols) * (TH + 12) + 12
    sheet.paste(Image.open(f"{COMB}/{sid}.jpg").resize((TW, round(TW * 600 / 1640))), (x, y))
    d.text((x + TW + 12, y), sid, font=fb, fill="black")
    t = re.sub(r"\s+", " ", TASK.get(sid, "")).strip()
    for j, line in enumerate(textwrap.wrap(t, 70)[:14]):
        d.text((x + TW + 12, y + 24 + j * 19), line, font=fnt, fill=(40, 40, 40))
sheet.save(X + "/contact_sheet_g40.jpg", quality=82)
print("rendered", sum(1 for s in status if s[1] == "y"), "of", len(jobs), "; manifest rows", len(body) + len(new_rows))
