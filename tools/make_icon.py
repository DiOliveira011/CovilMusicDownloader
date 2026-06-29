"""Generate a simple application icon (``assets/icons/covil.ico``).

Run with ``python tools/make_icon.py``. Requires Pillow. This produces a
placeholder green "C" icon so PyInstaller builds have something to embed; replace
it with real artwork whenever you like.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

_OUT = Path(__file__).resolve().parents[1] / "assets" / "icons" / "covil.ico"
_BG = (10, 14, 10, 255)
_FG = (111, 207, 83, 255)


def main() -> None:
    size = 256
    image = Image.new("RGBA", (size, size), _BG)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle([16, 16, size - 16, size - 16], radius=48, outline=_FG, width=10)
    try:
        font = ImageFont.truetype("segoeui.ttf", 150)
    except OSError:
        font = ImageFont.load_default()
    draw.text((size / 2, size / 2 - 10), "C", font=font, fill=_FG, anchor="mm")

    _OUT.parent.mkdir(parents=True, exist_ok=True)
    image.save(_OUT, sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print(f"Wrote {_OUT}")


if __name__ == "__main__":
    main()
