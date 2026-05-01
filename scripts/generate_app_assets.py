from __future__ import annotations

from pathlib import Path

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_IMAGE = PROJECT_ROOT / "ChatGPT Image Apr 18, 2026, 07_13_47 PM.png"
BUILD_DIR = PROJECT_ROOT / "build"
ICON_PNG = BUILD_DIR / "icon.png"
ICON_ICO = BUILD_DIR / "icon.ico"


def crop_logo(image: Image.Image) -> Image.Image:
  rgba = image.convert("RGBA")
  pixels = []
  for red, green, blue, alpha in rgba.getdata():
    if red >= 245 and green >= 245 and blue >= 245:
      pixels.append((255, 255, 255, 0))
    else:
      pixels.append((red, green, blue, alpha))

  rgba.putdata(pixels)
  bbox = rgba.getbbox()
  if bbox is None:
    return rgba

  left, top, right, bottom = bbox
  padding_x = max(8, int((right - left) * 0.08))
  padding_y = max(8, int((bottom - top) * 0.08))
  padded_box = (
    max(0, left - padding_x),
    max(0, top - padding_y),
    min(rgba.width, right + padding_x),
    min(rgba.height, bottom + padding_y)
  )
  return rgba.crop(padded_box)


def build_square_icon(image: Image.Image, size: int = 1024) -> Image.Image:
  canvas = Image.new("RGBA", (size, size), (255, 255, 255, 0))
  working = image.copy()
  working.thumbnail((int(size * 0.9), int(size * 0.9)), Image.Resampling.LANCZOS)
  offset = ((size - working.width) // 2, (size - working.height) // 2)
  canvas.paste(working, offset, working)
  return canvas


def main() -> None:
  if not SOURCE_IMAGE.exists():
    raise FileNotFoundError(f"Logo image not found at {SOURCE_IMAGE}")

  BUILD_DIR.mkdir(parents=True, exist_ok=True)

  source = Image.open(SOURCE_IMAGE)
  cropped_logo = crop_logo(source)
  icon = build_square_icon(cropped_logo)

  icon.save(ICON_PNG)
  icon.save(
    ICON_ICO,
    format="ICO",
    sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (24, 24), (16, 16)]
  )

  print(f"Saved {ICON_PNG}")
  print(f"Saved {ICON_ICO}")


if __name__ == "__main__":
  main()
