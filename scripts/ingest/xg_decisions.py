"""虛閣網定案：篇名／集別一律按虛閣網（2026-12 Kevin 決定）。一次性腳本，已執行；保留作紀錄。
- 改篇名；改集別（id 換成新集前綴並移正文檔，舊網址寫入 data/redirects.json）
- 《現代電影與有產階級》只留魯迅〈譯者附記〉；《無禮與非禮》無魯迅後記，整篇移除（譯作只收書目）
"""
import json, os, re, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = lambda *a: os.path.join(ROOT, *a)
W = json.load(open(P('data/works.json'), encoding='utf-8'))
by = {w['id']: w for w in W}
red = []

RENAME = {
 'yecao-005': '復仇', 'yecao-006': '復仇（其二）', 'yecao-009': '風箏說',
 'jiwaiji-031': '《癡花鬘》題記', 'jiwaijishiyi-077': '秋夜有感',
 'jiwaijishiyi-020': '啓事（關於鐵塔強姦案）', 'jiwaijishiyi-062': '偶成（文章如土欲何之）',
 'buyi-jiwai-089': '魯迅自傳', 'buyi-jiwai-019': '《□肱墓誌》考',
 'qiejieting2-011': '非有復譯不可', 'qiejieting-028': '拿破崙與隋那', 'guxiaoshuo-024': '陸氏異林',
 'nanqiang-018': '《蕭伯納在上海》', 'buyi-yiwen-023': '《俄羅斯的童話》',
}
MOVE = [('erxin-010', 'yecao', None), ('buyi-qita-002', 'yecao', 0),
        ('nanqiang-018', 'buyi-jiwai', None), ('buyi-yiwen-023', 'buyi-jiwai', None)] + \
       [(f'buyi-shi-00{i}', 'buyi-jiwai', None) for i in range(2, 8)]
for k, v in RENAME.items():
    by[k]['title'] = v

def sh(*a): subprocess.run(a, cwd=ROOT, check=True)
for old, coll, order in MOVE:
    w = by[old]
    mx = max(int(x['id'].rsplit('-', 1)[1]) for x in W if x['collection'] == coll and x['id'].startswith(coll + '-'))
    mo = max(x.get('order', 0) for x in W if x['collection'] == coll)
    new = f'{coll}-{mx + 1:03d}'
    oc = w['collection']
    sh('git', 'mv', f'data/texts/{oc}/{old}.html', f'data/texts/{coll}/{new}.html') if os.path.exists(P('data/texts', oc, old + '.html')) else None
    red.append({'from': f'works/{oc}/{old}.html', 'to': f'works/{coll}/{new}.html'})
    w.update(id=new, collection=coll, vol1938=None if coll.startswith('buyi') else 1,
             order=order if order is not None else mo + 1, movedFrom={'id': old, 'collection': oc, 'basis': '依虛閣網集別'})
    by[new] = w

# 現代電影與有產階級 → 只留譯者附記
t = open(P('data/texts/erxin/erxin-039.html'), encoding='utf-8').read()
i = t.index('<p class="pg" data-scan="416">')
body = t[i:].replace('譯者附記', '', 1)
note = ('<p class="draft-note">【OCR 初稿，待校】本篇據一九三八年版第4卷掃描頁（Commons《魯迅全集04 (1948).pdf》第 416–422 頁）自動辨識，'
        '原書標點未能還原，直排分段尚待對照原圖校對；錯字漏字在所難免。保留一九三八年版舊式用字。</p>\n')
open(P('data/texts/erxin/erxin-039.html'), 'w', encoding='utf-8').write(note + body)
w = by['erxin-039']
w.update(title='《現代電影與有產階級》譯者附記', kind='序跋',
         note='魯迅為岩崎昶〈現代電影與有產階級〉譯文所作附記（譯文本身不收）；OCR 初稿，待人工校對')
w['source']['note'] = '掃描第 416–422 頁，OCR 初稿；僅取魯迅附記'

# 無禮與非禮：無魯迅後記，整篇移除
os.remove(P('data/texts/jiwaijishiyi/jiwaijishiyi-085.html'))
sh('git', 'rm', '-q', '--cached', 'data/texts/jiwaijishiyi/jiwaijishiyi-085.html') if False else None
red.append({'from': 'works/jiwaijishiyi/jiwaijishiyi-085.html', 'to': 'works/jiwaijishiyi/index.html'})
W = [x for x in W if x['id'] != 'jiwaijishiyi-085']

json.dump(W, open(P('data/works.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(red, open(P('data/redirects.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(red, ensure_ascii=False, indent=1))
