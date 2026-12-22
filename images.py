"""Make the image copies build.py looks for. Run after adding or changing project images (needs Pillow):

    python3 images.py

- images/projects/<name>-600.webp and -900.webp: smaller copies for srcset
- images/og/<slug>.jpg: 1200x630 share image (link previews do not reliably show WebP or SVG)
"""
import glob, json, os, re
from PIL import Image, ImageOps

for src in glob.glob("images/projects/*.webp"):
    if re.search(r"-(600|900)\.webp$", src):
        continue
    im = Image.open(src)
    for w in (600, 900):
        im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(f"{src[:-5]}-{w}.webp", quality=80)

os.makedirs("images/og", exist_ok=True)
for p in json.load(open("data.json", encoding="utf-8"))["projects"]:
    src, out = p["image"].split("?")[0], f"images/og/{p['slug']}.jpg"
    if src.endswith(".svg"):
        # Pillow cannot read SVG: screenshot it at 1200x630 (e.g. headless Chrome) and save it as the .jpg by hand
        print(("ok, made by hand: " if os.path.exists(out) else "MISSING, make by hand: ") + out)
        continue
    ImageOps.fit(Image.open(src).convert("RGB"), (1200, 630), Image.LANCZOS, centering=(0.5, 0)).save(out, quality=85)
