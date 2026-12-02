"""Add or replace the photo of one vehicle model (creates the large, card and thumbnail sizes plus the credit entry).

    python frontend/scripts/add_photo.py "Ather 450X" C:\\path\\to\\photo.jpg --author "Your name"
The name must be "<brand> <model>" exactly as in the Vehicles page. Use only photos you may publish. Needs: pip install pillow
"""
import argparse
import json
import re
from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("name")
ap.add_argument("image")
ap.add_argument("--author", default="RIDO")
ap.add_argument("--title", default="")
ap.add_argument("--license", default="Used with permission")
ap.add_argument("--license-url", default="")
ap.add_argument("--page", default="")
a = ap.parse_args()

slug = re.sub(r"[^a-z0-9]+", "-", a.name.lower()).strip("-")
src = ImageOps.exif_transpose(Image.open(a.image)).convert("RGB")
for suffix, box, q in (("", (960, 800), 80), ("-m", (640, 520), 74), ("-s", (260, 200), 82)):
    im = src.copy()
    im.thumbnail(box, Image.LANCZOS)
    im.save(ROOT / "public" / "vehicles" / f"{slug}{suffix}.webp", quality=q, method=6)
f = ROOT / "src" / "vehiclePhotos.json"
rows = [r for r in json.loads(f.read_text("utf-8")) if r["name"].lower() != a.name.lower()]
rows.append({"name": a.name, "file": f"{slug}.webp", "title": a.title or a.name, "author": a.author, "license": a.license,
             "license_url": a.license_url, "page": a.page})
f.write_text(json.dumps(rows, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
print(f"added {a.name}; now run: npm run build")
