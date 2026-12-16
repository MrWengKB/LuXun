"""批次四：以虛閣網正文替換 OCR 初稿——《唐宋傳奇集》48 篇（隋遺錄、海山記、楊太真外傳依 1938 年版上下分篇切開）、《古小說鉤沈》6 種。"""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(__file__))
import xg_lib as L, xuges
D = L.Data()
def paras(sec, files):
    t, ps, notes = L.fetch_item(sec, files)
    return [L.conv(p) for p in ps]
def author_of(w):
    m = re.search(r'撰者：([^。]+)', w.get('note', '')); return m.group(1) if m else ''
def render(w, ps, site_note=''):
    au = author_of(w)
    if ps and re.fullmatch(r'.{1,14}撰', ps[0]): au, ps = ps[0][:-1], ps[1:]
    head = f'<p class="byline">{au}</p>\n' if au else ''
    return head + L.para_html(ps)
def finish(w, sec, f, note):
    w['source'] = L.src(sec, f, note)
    w['note'] = f'撰者：{author_of(w)}' if author_of(w) else None
    if not w['note']: w.pop('note')
# ---- 唐宋傳奇集 ----
ix = {h: (n, sp) for h, n, sp in xuges.index('tcq')}
MAP = {f'{i:02d}.htm': f'tangsong-{i:03d}' for i in range(1, 33)}
MAP.update({'35.htm': 'tangsong-037', '36.htm': 'tangsong-038', '37.htm': 'tangsong-039'})
MAP.update({f'{i}.htm': f'tangsong-{i:03d}' for i in range(42, 49)})
SPLIT = {'33.htm': ('tangsong-033', 'tangsong-034', '帝幸月觀'), '34.htm': ('tangsong-035', 'tangsong-036', '大業六年，後苑'),
         '38.htm': ('tangsong-040', 'tangsong-041', '初，開元末，江陵進乳柑橘')}
n = 0
for f, wid in MAP.items():
    w = D.by[wid]; ps = paras('tcq', ix[f][1])
    D.write_text(w, render(w, ps)); finish(w, 'tcq', f, '原為 OCR 初稿，據虛閣網正文替換；保留 1938 年版次序與分篇'); n += 1
for f, (a, b, anchor) in SPLIT.items():
    ps = paras('tcq', ix[f][1])
    k = next(i for i, p in enumerate(ps) if p.startswith(anchor))
    for wid, part in ((a, ps[:k]), (b, ps[k:])):
        w = D.by[wid]
        D.write_text(w, render(w, part)); finish(w, 'tcq', f, '原為 OCR 初稿，據虛閣網正文替換；站上合為一篇，依 1938 年版上下卷切開'); n += 1
print('唐宋傳奇集 替換', n)
# ---- 古小說鉤沈 ----
gx = {h: (n, sp) for h, n, sp in xuges.index('gxs')}
m = 0
for f, wid in {'46.htm': 'guxiaoshuo-032', '47.htm': 'guxiaoshuo-033', '48.htm': 'guxiaoshuo-034', '57.htm': 'guxiaoshuo-035', '63.htm': 'guxiaoshuo-036', '64.htm': 'guxiaoshuo-037'}.items():
    w = D.by[wid]; ps = paras('gxs', gx[f][1])
    D.write_text(w, L.para_html(ps)); w['source'] = L.src('gxs', f, '原為 OCR 初稿，據虛閣網正文替換' + ('（站上篇名作「詳異記」，疑誤）' if wid.endswith('037') else ''))
    w.pop('note', None); m += 1
print('古小說鉤沈 替換', m)
D.save()
