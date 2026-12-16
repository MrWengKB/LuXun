"""批次三：集外集拾遺補編 8 篇、集外集三篇通信覆函與《奔流》編校後記、花邊文學〈論「花邊文學」〉、《範子計然》序。"""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(__file__))
import xg_lib as L, xuges
D = L.Data()
def W(d, src_, cal='solar'): return {'date': d, 'calendar': cal, 'source': src_}
def P(d, venue, src_='據注釋所記首次發表日期'): return {'date': d, 'venue': venue, 'source': src_}
def body_of(sec, f, cut=None):
    t, ps, notes = L.fetch_item(sec, [f])
    if cut:
        for i, p in enumerate(ps):
            if p.startswith(cut): ps = ps[:i]; break
    return [L.conv(p) for p in ps], notes
def place(coll, sec, new_by_file, extra_after=None):
    """依站上目次順序決定位置：新篇放在站上前一篇（本庫已有者）之後。回傳新的 id 序列。"""
    cur = [w['id'] for w in sorted([w for w in D.works if w['collection'] == coll], key=lambda w: w['order'])]
    byn = {L.norm(re.sub(r'^《([^《》]*)》$', r'\1', D.by[i]['title'])): i for i in cur}
    final = list(cur)
    last = None
    for h, n, sp in xuges.index(sec):
        if h in new_by_file:
            nid = new_by_file[h]
            if nid in final: final.remove(nid)
            final.insert(final.index(last) + 1 if last else 0, nid)
            last = nid
        else:
            i = byn.get(L.norm(re.sub(r'^《([^《》]*)》$', r'\1', n)))
            if i: last = i
    for k, v in (extra_after or {}).items():
        final.remove(k); final.insert(final.index(v) + 1, k)
    return final
log = []
# ---------- 集外集拾遺補編 → buyi-jiwai ----------
C = 'buyi-jiwai'
JSB = {   # 站上檔 -> (標題, 欄位)
    '010.htm': ('軍界痛言', dict(year=1912, yearBasis='published', published=P('1912-01-16', '紹興《越鐸日報》第十四號「自由言論」欄，署名樹'))),
    '022.htm': ('《美術》雜誌第一期', dict(year=1918, yearBasis='published', published=P('1918-12-29', '《每週評論》第二號「批評欄」，署名庚言'))),
    '107.htm': ('關於《鷺華》', dict(year=1934, yearBasis='written', written=W('1934-04', '注釋：據手跡編入，寫於1934年4月下旬'))),
    '119.htm': ('《中國新文學大系》小說二集編選感想', dict(year=1935, yearBasis='published', published=P('1935-02', '《中國新文學大系》樣本（上海良友圖書印刷公司）'))),
    '134.htm': ('《中國礦產志》徵求資料廣告', dict(year=1907, yearBasis='published', published=P('1907-02-27', '《中國礦產志》徵訂三版封底'))),
    '135.htm': ('《域外小說集》第一冊', dict(year=1909, yearBasis='published', published=P('1909-04-17', '上海《時報》第一版'))),
    '180.htm': ('和仲弟送別元韻並跋', dict(year=1901, yearBasis='written', written=W('1901-04', '注釋：錄自周作人日記，寫於1901年4月初；文末署「辛丑仲春」'))),
    '182.htm': ('挽丁耀卿', dict(year=1902, yearBasis='written', written=W('1902-01-12', '注釋：錄自周作人日記，寫於1902年1月12日（農曆光緒二十七年十二月初三）'))),
}
new = {}
for f, (title, fld) in JSB.items():
    ps, notes = body_of('jwjsybb', f)
    kind = '詩' if title in ('和仲弟送別元韻並跋', '挽丁耀卿') else '雜文'
    rec = {'title': title, 'collection': C, 'vol1938': None, 'kind': kind, 'order': 0, **fld, 'source': L.src('jwjsybb', f)}
    new[f] = D.add(rec, L.para_html(ps)); log.append((title, fld['year']))
D.reorder(C, place(C, 'jwjsybb', new))
# ---------- 集外集 → jiwaiji ----------
C = 'jiwaiji'
new = {}; extra = {}
ps, notes = body_of('jwj', '32.htm', '【备考】')
w = D.by['jiwaiji-033']; D.write_text(w, L.para_html(ps))
w.update(title='通信（復黴江）', year=1925, yearBasis='written', kind='書信', group='一九二五年',
         written=W('1925-09-01', '文末署「九月一日」，年據發表年'), published=P('1925-09-04', '《莽原》週刊第二十期'))
w['source'] = L.src('jwj', '32.htm', '維基文庫僅為消歧義頁，據虛閣網補入覆函；來信見「備考：來信（黴江）」')
log.append((w['title'], 1925))
ps, notes = body_of('jwj', '35.htm', '【备考】')
rec = {'title': '通信（復未名先生）', 'collection': C, 'vol1938': 7, 'kind': '書信', 'order': 0, 'group': '一九二六年', 'year': 1926, 'yearBasis': 'published',
       'published': P('1926-06-25', '《莽原》半月刊第十二期'), 'source': L.src('jwj', '35.htm', '來信見「備考：來信（未名）」')}
new['35.htm'] = D.add(rec, L.para_html(ps)); log.append((rec['title'], 1926))
ps, notes = body_of('jwj', '38.htm', '【备考】')
rec = {'title': '通訊（復逢漢先生）', 'collection': C, 'vol1938': 7, 'kind': '書信', 'order': 0, 'group': '一九二九年', 'year': 1929, 'yearBasis': 'written',
       'written': W('1929-06-25', '文末署「六月二十五日，于上海」，年據發表年'), 'published': P('1929-07-20', '《奔流》月刊第二卷第三期'), 'source': L.src('jwj', '38.htm', '來信見「備考：關於孫用先生的幾首譯詩（張逢漢）」')}
new['38.htm'] = D.add(rec, L.para_html(ps)); log.append((rec['title'], 1929))
# 《奔流》編校後記 十二則，逐則繫年
NUMS = '一二三四五六七八九十'
def zh(n): return NUMS[n-1] if n <= 10 else '十' + NUMS[n-11]
ix = [x for x in xuges.index('jwj') if '奔流' in x[1]][0]
bf = []
for k, f in enumerate(ix[2], 1):
    ps, notes = body_of('jwj', f)
    if ps and ps[0] == zh(k): ps = ps[1:]
    d = L.last_date(ps)
    if k == 11: d = (1929, 8, 11)
    rec = {'title': f'《奔流》編校後記（{zh(k)}）', 'collection': C, 'vol1938': 7, 'kind': '序跋', 'order': 0, 'group': '一九二八年' if d[0] == 1928 else '一九二九年',
           'year': d[0], 'yearBasis': 'written', 'written': W(L.fmt(d), '文末署' + ('；「魯迅。八月十一日」年據前後期推定' if k == 11 else '')),
           'source': L.src('jwj', f, '站上分十二則')}
    bf.append(D.add(rec, L.para_html(ps))); log.append((rec['title'], d[0]))
final = place(C, 'jwj', new, {'jiwaiji-033': 'jiwaiji-029', 'jiwaiji-030': 'jiwaiji-033', 'jiwaiji-034': new['35.htm'], 'jiwaiji-037': new['38.htm']})
# 奔流編校後記接在全集末
for i in bf: final.remove(i)
final += bf
D.reorder(C, final)
# ---------- 花邊文學 ----------
ps, notes = body_of('hbwx', '28.htm')
rec = {'title': '論「花邊文學」', 'collection': 'bianwen', 'vol1938': None, 'kind': '雜文', 'order': 0, 'year': 1934, 'yearBasis': 'published',
       'published': P('1934-06-28', '《申報·自由談》'), 'source': L.src('hbwx', '28.htm')}
w0 = next(w for w in D.works if w['collection'] == 'bianwen'); rec['vol1938'] = w0['vol1938']
nid = D.add(rec, L.para_html(ps)); log.append((rec['title'], 1934))
D.reorder('bianwen', place('bianwen', 'hbwx', {'28.htm': nid}))
# ---------- 古籍序跋 ----------
ps, notes = body_of('gjxb', '12.htm')
rec = {'title': '《範子計然》序', 'collection': 'buyi-guji', 'vol1938': None, 'kind': '序跋', 'order': 0, 'year': 1914, 'yearBasis': 'estimated',
       'yearNote': '寫作時間未詳（注釋：據手稿編入），依同期輯校古籍序跋估定', 'source': L.src('gjxb', '12.htm')}
nid = D.add(rec, L.para_html(ps)); log.append((rec['title'], 1914))
D.reorder('buyi-guji', place('buyi-guji', 'gjxb', {'12.htm': nid}))
D.save()
for l in log: print(*l)
