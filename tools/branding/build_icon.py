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


def check_official(folder: Path) -> None:
    """Stop when an official file differs from the delivered one; a new delivery needs a reviewed change of the manifest."""
    official = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))["official"]
    changed = [name for name, sha in official.items() if hashlib.sha256((folder / name).read_bytes()).hexdigest() != sha]
    if changed:
        raise SystemExit("Differs from the official file: " + ", ".join(changed))


def main() -> None:
    check_official(BRAND)
    images = {s: render(s) for s in SIZES}
    (BRAND / "icon").mkdir(exist_ok=True)
    for size, image in images.items():
        image.save(BRAND / f"icon/NexORIS-{size}.png")
    images[256].save(BRAND / "NexORIS.ico", sizes=[(s, s) for s in SIZES],
                     append_images=[images[s] for s in SIZES[:-1]])


if __name__ == "__main__":
    main()
