import json, csv, shutil
from pathlib import Path
R = Path.home() / "rss"; SRC = R / "sources"; M = R / "m34"
ids = ["2401e39859114669bfbbf23ba8108c09", "2995586ea7d4433388afed79d43503d5", "6a55d63c76624e40af8963df00c058db",
       "6ea801efd05f425c9cc214812aec6d45", "86103c97131641ec8caf2cd2d58b427e", "9c52c67308cd42889489eebdb7563dda",
       "a7e5fe5e97d7438ea8dd6a551b93a975", "ca7775494bf64b1fa88ff5dbcebf0d3a", "fe5f0e5ed62c40d9839b5d814c700572",
       "82bc321230714ff59cf3605e49e915be", "GX011417_5238ab1466f4"]
# queue first: restore the pre-prep order, append the 11 at the end
shutil.copy(M / "m34_queue.csv.bak_soft10_preprep", M / "m34_queue.csv.tmp")
have = {r["scene_id"] for r in csv.DictReader(open(M / "m34_queue.csv.tmp"))}
with open(M / "m34_queue.csv.tmp", "a", newline="") as f:
    w = csv.writer(f)
    for k in ids:
        if f"egoinfinity__{k}" not in have:
            w.writerow([f"egoinfinity__{k}", "any"])
(M / "m34_queue.csv.tmp").replace(M / "m34_queue.csv")
rows = list(csv.DictReader(open(M / "m34_queue.csv"))); print("queue rows", len(rows))
fam = {"86103c97131641ec8caf2cd2d58b427e": "other", "82bc321230714ff59cf3605e49e915be": "stacking_palletizing",
       "GX011417_5238ab1466f4": "snap_fit_assembly_insertion"}
for k in ids:
    d = SRC / f"egoinfinity__{k}"; h = d / "job.json.hold"; j = json.loads(h.read_text())
    j["family"] = fam.get(k, "wiping_cleaning"); j["material"] = "flexible"
    j["work_description"] = j["work_description"].replace("Its mechanism must be modelled", "Its soft objects and mechanisms must be modelled")
    cam = d / "camera.json"
    if cam.exists():
        c = json.loads(cam.read_text()); vd = c["frames_video"] / c["fps_video"]; real = c["duration_s"]
        if real > 1.3 * vd:
            pa = d / "previous_attempts.md"; t = pa.read_text()
            t = t.replace(f"({vd:.1f} s, 30 fps)", f"({vd:.1f} s of video)")
            rate = c["frames_source"] / real; x = real / vd
            t += ("\nSPEED NOTE: this capture really lasts %.1f s (camera timestamps), but its frames were recorded at about "
                  "%.0f fps while the file header says %.0f, so clip.mp4 plays about %.1fx faster than real: real motions are "
                  "%.1fx slower than they look.\n" % (real, rate, c["fps_source"], x, x))
            pa.write_text(t); print("speed note", k, round(vd, 1), round(real, 1))
    h.write_text(json.dumps(j, indent=2, ensure_ascii=False))
print("jobs patched", len(ids))
