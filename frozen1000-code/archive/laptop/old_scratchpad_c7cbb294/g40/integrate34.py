"""Fold the 34 rebuilt-scene renders (ctl compare: render | first clip frame) into renders/rss + renders/manifest.csv,
build combined rows (frame | scene, 800x600 cells, 40 px gap), renders/overleaf_g34.csv, contact_sheet_g34.jpg,
~/Desktop/gallery_missing34_status.csv. egoinfinity__347354e9 falls back to its restored-twin render if no rebuild rendered."""
import csv, json, os, re, shutil, textwrap
from PIL import Image, ImageDraw, ImageFont
S = "/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad"; G = S + "/gallery"; X = S + "/g40"
R = G + "/renders"; OUTR = X + "/out/rss"; TMP = X + "/out/temp_not_final"; COMB = X + "/combined34"; os.makedirs(COMB, exist_ok=True)
jobs = [l.rstrip("\n").split("\t") for l in open(X + "/jobs34.tsv")]
TASK = {}
for f in ("task_all.json", "task_lines.json"):
    TASK.update({k: v for k, v in json.load(open(os.path.join(G, f))).items() if v and k not in TASK})
CELL = (800, 600); GAP3 = 40
def crop_to(im, size):
    w, h = size; r = max(w / im.width, h / im.height)
    im = im.resize((max(w, round(im.width * r)), max(h, round(im.height * r))), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))
man = list(csv.reader(open(R + "/manifest.csv"))); head, body = man[0], man[1:]
ids = {j[0] for j in jobs}; body = [r for r in body if r[0] not in ids]
status, new_rows, tiles = [], [], []
for sid, fmt, _ in jobs:
    p, note = f"{OUTR}/{sid}.png", "rendered from the rebuilt twin (gs://rss-frozen1000-sync/rebuilt_missing)"
    if not os.path.exists(p) and os.path.exists(f"{TMP}/{sid}.png"):
        p, note = f"{TMP}/{sid}.png", "no rebuild landed: rendered from the restored twin (rss/_dropped_isaacfail_20261109)"
    if not os.path.exists(p):
        status.append((sid, "n", "no render (rebuild missing or render failed; see VM ~/g40/logs/watch.log)")); continue
    shutil.copyfile(p, f"{R}/rss/{sid}.png")
    new_rows.append([sid, "eval" if sid.startswith("eval_") else sid.split("__")[0], f"{R}/rss/{sid}.png", "rendered_rss", "0"])
    im = Image.open(p).convert("RGB")
    scene = crop_to(im.crop((0, 0, im.width // 2, im.height)), CELL)
    frame = crop_to(im.crop((im.width - im.width // 2, 0, im.width, im.height)), CELL)
    tile = Image.new("RGB", (CELL[0] * 2 + GAP3, CELL[1]), (255, 255, 255))
    tile.paste(frame, (0, 0)); tile.paste(scene, (CELL[0] + GAP3, 0)); tile.save(f"{COMB}/{sid}.jpg", quality=85, optimize=True)
    tiles.append(sid); status.append((sid, "y", note))
with open(R + "/manifest.csv", "w", newline="") as f:
    csv.writer(f).writerows([head] + body + new_rows)
with open(R + "/overleaf_g34.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["scene_id", "image"]); w.writerows([[r[0], r[2]] for r in new_rows])
with open("/home/test/Desktop/gallery_missing34_status.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["scene", "rendered", "reason_if_not_or_note"]); w.writerows(status)
TW, TH = 820, 300; TXT = 640; fnt = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 15)
cols = 2; rows = max(1, (len(tiles) + cols - 1) // cols); CW = TW + TXT + 30
sheet = Image.new("RGB", (cols * CW, rows * (TH + 12) + 12), "white"); d = ImageDraw.Draw(sheet)
for k, sid in enumerate(tiles):
    x, y = (k % cols) * CW + 10, (k // cols) * (TH + 12) + 12
    sheet.paste(Image.open(f"{COMB}/{sid}.jpg").resize((TW, TH)), (x, y))
    d.text((x + TW + 12, y), sid, font=fb, fill="black")
    for j, line in enumerate(textwrap.wrap(re.sub(r"\s+", " ", TASK.get(sid, "")).strip(), 70)[:14]):
        d.text((x + TW + 12, y + 24 + j * 19), line, font=fnt, fill=(40, 40, 40))
sheet.save(X + "/contact_sheet_g34.jpg", quality=82)
print("rendered", len(tiles), "of", len(jobs), "; manifest rows", len(body) + len(new_rows))
