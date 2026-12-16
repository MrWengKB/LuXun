"""由 assets/src/luxun-portrait-woodcut.png 裁出正圓形頭像（透明外圈）。
輸出 assets/luxun-portrait-{96,192,384}.{png,webp}"""
from pathlib import Path
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parent.parent
src = Image.open(ROOT / "assets/src/luxun-portrait-woodcut.png").convert("RGB")
# 臉部（雙眼與鼻、嘴之間）置於圓心；頭髮頂離圓邊留空，頂部超出木刻邊框處以深色補底
cx, cy, r = 770, 410, 470
inner = (40, 38, 1495, 985)  # 木刻邊框內緣
canvas = Image.new("RGB", (src.width, src.height + 300), (22, 20, 18))
canvas.paste(src.crop(inner), (inner[0], inner[1] + 300))
# 接縫處向上漸暗，避免平塗硬邊
y0 = inner[1] + 300
fade = Image.new("L", canvas.size, 0)
for i in range(70):
    ImageDraw.Draw(fade).line([(0, y0 + i), (canvas.width, y0 + i)], fill=int(255 * (1 - i / 70) ** 1.5))
canvas.paste(Image.new("RGB", canvas.size, (22, 20, 18)), (0, 0), fade)
sq = canvas.crop((cx - r, cy + 300 - r, cx + r, cy + 300 + r))
for size in (96, 192, 384):
    big = sq.resize((size * 4, size * 4), Image.LANCZOS)
    mask = Image.new("L", big.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, big.size[0] - 1, big.size[1] - 1), fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)
    im = big.resize((size, size), Image.LANCZOS).convert("RGBA")
    im.putalpha(mask)
    im.save(ROOT / f"assets/luxun-portrait-{size}.png", optimize=True)
    im.save(ROOT / f"assets/luxun-portrait-{size}.webp", quality=88, method=6)
