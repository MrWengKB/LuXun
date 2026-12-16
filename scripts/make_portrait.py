"""由 assets/src/luxun-portrait-woodcut.png 裁出正圓形頭像（透明外圈）。
輸出 assets/luxun-portrait-{96,192,384}.{png,webp}"""
from pathlib import Path
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parent.parent
src = Image.open(ROOT / "assets/src/luxun-portrait-woodcut.png").convert("RGB")
cx, cy, r = 760, 505, 468  # 臉部置中，圓完全落在木刻邊框內
sq = src.crop((cx - r, cy - r, cx + r, cy + r))
for size in (96, 192, 384):
    big = sq.resize((size * 4, size * 4), Image.LANCZOS)
    mask = Image.new("L", big.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, big.size[0] - 1, big.size[1] - 1), fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)
    im = big.resize((size, size), Image.LANCZOS).convert("RGBA")
    im.putalpha(mask)
    im.save(ROOT / f"assets/luxun-portrait-{size}.png", optimize=True)
    im.save(ROOT / f"assets/luxun-portrait-{size}.webp", quality=88, method=6)
