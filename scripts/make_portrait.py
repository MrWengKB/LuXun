"""由 assets/src/luxun-portrait-woodcut.png 裁出正圓形頭像（透明外圈）。
輸出 assets/luxun-portrait-{96,192,384}.{png,webp}"""
from pathlib import Path
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parent.parent
src = Image.open(ROOT / "assets/src/luxun-portrait-woodcut.png").convert("RGB")
# 臉部偏上（原木刻構圖）；頭髮之上補一段與背景同質的斜線紋（取自左側背景），頭髮不貼圓邊
cx, cy, r = 770, 480, 468
canvas = src.copy()
patch = src.crop((60, 42, 460, 82))  # 左上背景斜線紋，高 40
x = 30
flip = False
while x < src.width - 30:
    canvas.paste(patch.transpose(Image.FLIP_LEFT_RIGHT) if flip else patch, (x, 0))
    x += patch.width
    flip = not flip
sq = canvas.crop((cx - r, cy - r, cx + r, cy + r))
for size in (96, 192, 384):
    big = sq.resize((size * 4, size * 4), Image.LANCZOS)
    mask = Image.new("L", big.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, big.size[0] - 1, big.size[1] - 1), fill=255)
    mask = mask.resize((size, size), Image.LANCZOS)
    im = big.resize((size, size), Image.LANCZOS).convert("RGBA")
    im.putalpha(mask)
    im.save(ROOT / f"assets/luxun-portrait-{size}.png", optimize=True)
    im.save(ROOT / f"assets/luxun-portrait-{size}.webp", quality=88, method=6)
