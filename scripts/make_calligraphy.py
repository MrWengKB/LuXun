#!/usr/bin/env python3
"""從魯迅 1931 年手書〈自題小像〉剪字並輸出資產：
 assets/hanxing-angu-yuan.{png,svg}  「寒星闇故園」題字（透明底黑字，svg 為描摹向量）
 favicon.svg / favicon-*.png / apple-touch-icon.png  「魯」黑底白字
用法：python3 scripts/make_calligraphy.py   （需要 pillow numpy scipy potracer）
"""
import base64, io
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
import potrace

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'assets/src/zitiixiaoxiang-1931.jpg'
im = Image.open(SRC).convert('RGB')
S = 4
BOX = {'han': (300, 740, 365, 850), 'xing': (212, 108, 272, 195), 'an': (288, 292, 364, 374),
       'gu': (290, 370, 364, 447), 'yuan': (294, 446, 368, 542), 'lu': (44, 650, 102, 720)}

def alpha(box):
    c = im.crop(box); c = c.resize((c.width * S, c.height * S), Image.LANCZOS)
    a = np.asarray(c).astype(float)
    L = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    bg = ndi.gaussian_filter(ndi.maximum_filter(L, size=61), 25)
    d = np.clip((bg - L) / bg, 0, 1)
    al = np.clip((d - 0.22) / 0.28, 0, 1)
    m = al > 0.5
    lab, n = ndi.label(ndi.binary_dilation(m, iterations=6))
    if n:
        sz = ndi.sum(m, lab, range(1, n + 1))
        al = al * np.isin(lab, [i + 1 for i, s in enumerate(sz) if s >= 0.08 * max(sz)])
    ys, xs = np.where(al > 0.3)
    return al[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

def trace(al, turd=40):
    bm = potrace.Bitmap(al <= 0.5)
    pl = bm.trace(turdsize=turd, alphamax=1.0, opttolerance=0.4)
    parts = []
    for cv in pl:
        s = cv.start_point; p = [f'M{s.x:.1f},{s.y:.1f}']
        for sg in cv.segments:
            if sg.is_corner: p.append(f'L{sg.c.x:.1f},{sg.c.y:.1f}L{sg.end_point.x:.1f},{sg.end_point.y:.1f}')
            else: p.append(f'C{sg.c1.x:.1f},{sg.c1.y:.1f} {sg.c2.x:.1f},{sg.c2.y:.1f} {sg.end_point.x:.1f},{sg.end_point.y:.1f}')
        parts.append(''.join(p) + 'Z')
    return ''.join(parts)

G = {k: alpha(b) for k, b in BOX.items()}

# ---- 題字：寒星闇故園（左起橫排）----
order = ['han', 'xing', 'an', 'gu', 'yuan']
H = max(G[k].shape[0] for k in order); gap = 70
W = sum(G[k].shape[1] for k in order) + gap * (len(order) - 1)
pad = 30
cv = np.zeros((H + 2 * pad, W + 2 * pad)); x = pad; paths = []
for k in order:
    g = G[k]; y = pad + (H - g.shape[0]) // 2
    cv[y:y + g.shape[0], x:x + g.shape[1]] = np.maximum(cv[y:y + g.shape[0], x:x + g.shape[1]], g)
    x += g.shape[1] + gap
out = ROOT / 'assets'
rgba = np.zeros(cv.shape + (4,), np.uint8); rgba[..., 3] = (cv * 255).astype(np.uint8)
Image.fromarray(rgba, 'RGBA').save(out / 'hanxing-angu-yuan.png', optimize=True)
white = Image.new('RGB', cv.shape[::-1], 'white'); white.paste(Image.fromarray(rgba, 'RGBA'), mask=Image.fromarray(rgba[..., 3]))
white.save(out / 'hanxing-angu-yuan-white.png', optimize=True)
(out / 'hanxing-angu-yuan.svg').write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {cv.shape[1]} {cv.shape[0]}" role="img" aria-label="寒星闇故園"><path fill="currentColor" fill-rule="evenodd" d="{trace(cv)}"/></svg>')

# ---- favicon：魯，黑底白字 ----
def icon(size, ratio=0.70, radius=0.0):
    g = G['lu']; sc = size * ratio / max(g.shape)
    g2 = Image.fromarray((g * 255).astype(np.uint8)).resize((max(1, round(g.shape[1] * sc)), max(1, round(g.shape[0] * sc))), Image.LANCZOS)
    base = Image.new('RGB', (size, size), 'black')
    base.paste(Image.new('RGB', g2.size, 'white'), ((size - g2.width) // 2, (size - g2.height) // 2), g2)
    return base
for n, s in [('favicon-32.png', 32), ('favicon-192.png', 192), ('favicon-512.png', 512), ('apple-touch-icon.png', 180)]:
    icon(s, 0.74 if s <= 48 else 0.66).save(ROOT / n, optimize=True)
icon(48, .74).save(ROOT / 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)])
g = G['lu']; h, w = g.shape; sc = 64 * 0.72 / max(h, w)
d = trace(g)
(ROOT / 'favicon.svg').write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" fill="#000"/>'
    f'<path fill="#fff" fill-rule="evenodd" transform="translate({(64 - w * sc) / 2:.2f} {(64 - h * sc) / 2:.2f}) scale({sc:.5f})" d="{d}"/></svg>')
print('done')
