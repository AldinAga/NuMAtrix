"""Build the Windows icon and PNG sizes from the official vector icon.

The SVG is rendered as supplied: no recoloring, cropping or stretching.
Usage: pip install cairosvg pillow && python tools/branding/build_icon.py
"""
import hashlib
import io
import json
from pathlib import Path

import cairosvg
from PIL import Image

BRAND = Path(__file__).resolve().parents[2] / "assets/branding/nexoris"
SIZES = [16, 20, 24, 32, 40, 48, 64, 128, 256]


def render(size: int) -> Image.Image:
    png = cairosvg.svg2png(url=str(BRAND / "NexORIS-icon.svg"), output_width=size, output_height=size)
    return Image.open(io.BytesIO(png)).convert("RGBA")


def main() -> None:
    images = {s: render(s) for s in SIZES}
    (BRAND / "icon").mkdir(exist_ok=True)
    for size, image in images.items():
        image.save(BRAND / f"icon/NexORIS-{size}.png")
    images[256].save(BRAND / "NexORIS.ico", sizes=[(s, s) for s in SIZES],
                     append_images=[images[s] for s in SIZES[:-1]])
    official = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(BRAND.glob("*.svg"))}
    manifest = {"source": "Supplied by the owner on 2026-12-23", "official": official,
                "derived": {"NexORIS.ico": {"from": "NexORIS-icon.svg", "sizes": SIZES}}}
    (BRAND / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
