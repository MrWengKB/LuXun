"""批次二：《譯文序跋集》（buyi-yiwen）據虛閣網補齊缺篇，並以站上序跋替換維基文庫僅錄目次者。"""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(__file__))
import xg_lib as L, xuges
D = L.Data()
COLL = 'buyi-yiwen'
def key(t): return re.sub(r'^《([^《》]*)》$', r'\1', t)
ours = {L.norm(key(w['title'])): w for w in D.works if w['collection'] == COLL}
REPLACE = {'月界旅行', '桃色的云', '桃色的雲', '苦悶的象徵', '十月', '表', '出了象牙之塔'}   # 維基文庫僅錄目次／誤錄他篇
SKIP = {'山民牧唱', '死魂靈'}                                              # 本庫已分篇收錄
# 手動繫年：標題 -> ('w', written日期, 依據) | ('p', 發表日期, 刊物)
MAN = {
    '域外小說集': ('w', '1909-02-05', '序言署「己酉正月十五日」，農曆換算為公曆'),
    '月界旅行': ('w', '1903', '文末署「癸卯新秋」'),
    '《憶愛羅先珂華希理君》譯者附記': ('p', '1922-05-14', '《晨報副鐫》'),
    '《信州雜記》譯者附記': ('w', '1927-11-26', '文末署「一九二七，一一，二六」'),
    '《Vl．G．理定自傳》譯者附記': ('w', '1929-11-18', '文末署「一九二九年十一月十八夜」'),
    '《農夫》譯者附記': ('w', '1928-10-27', '文末署「十月二十七日寫訖」，年據發表年'),
    '《藝術都會的巴黎》譯者附記': ('p', '1934-09', '《譯文》月刊第一卷第一期'),
    '《村婦》譯者附記': ('p', '1935-09', '《譯文》月刊終刊號'),
    '《跳蚤》譯者附記': ('p', '1928-11', '《奔流》月刊第一卷第六期'),
    '《坦波林之歌》譯者附記': ('p', '1928-11', '《奔流》月刊第一卷第六期'),
}
def headingish(p): return len(p) <= 32 and not re.search(r'[。，；！？]', p)
def build(sec, sp, bundle):
    pieces = []; notes_all = ''
    for f in sp:
        t, ps, notes = L.fetch_item(sec, [f])
        ps = [L.conv(p) for p in ps]; notes_all += notes
        if bundle and ps and headingish(ps[0]) and not re.fullmatch(r'[（(].*[）)]', ps[0]):
            pieces.append((ps[0], ps[1:]))
        elif bundle and pieces:
            pieces[-1][1].extend(ps)
        else:
            pieces.append((None, ps))
    out = []
    for hd, ps in pieces:
        if hd: out.append('<h2>' + hd + '</h2>')
        out.append(L.para_html(ps))
    return '\n'.join(out), pieces[0][1], notes_all
def fields(title, first, notes):
    if title in MAN:
        m = MAN[title]
        if m[0] == 'w':
            return {'year': int(m[1][:4]), 'yearBasis': 'written', 'written': {'date': m[1], 'calendar': 'solar', 'source': m[2]}}
        return {'year': int(m[1][:4]), 'yearBasis': 'published', 'published': {'date': m[1], 'venue': m[2], 'source': '據注釋所記首次發表日期'}}
    d = L.last_date(first)
    if d:
        return {'year': d[0], 'yearBasis': 'written', 'written': {'date': L.fmt(d), 'calendar': 'solar', 'source': '文末署'}}
    pd, venue = L.pub_info(notes)
    if pd:
        r = {'year': pd[0], 'yearBasis': 'published', 'published': {'date': L.fmt(pd), 'source': '據注釋所記首次發表日期'}}
        if venue: r['published']['venue'] = venue
        return r
    return None
def main():
    seq = []; log = []
    for h, n, sp in xuges.index('ywx'):
        title = key(L.conv(n))
        w = ours.get(L.norm(key(n)))
        if title in SKIP:
            if w: seq.append(w['id'])
            continue
        if w is not None and title not in REPLACE:
            seq.append(w['id']); continue
        body, first, notes = build('ywx', sp, len(sp) > 1)
        f = fields(L.conv(n) if L.conv(n) in MAN else title, first, notes)
        if f is None: print('!! 無繫年', title); continue
        source = L.src('ywx', h, ('維基文庫僅錄目次或誤錄他篇，據虛閣網改為序跋全文' if w else ''))
        if w is None:
            rec = {'title': title, 'collection': COLL, 'vol1938': None, 'kind': '序跋', 'order': 0, **f, 'source': source}
            wid = D.add(rec, body); log.append(('新增', title, f['year'], f['yearBasis']))
        else:
            wid = w['id']; D.write_text(w, body)
            for k in ('written', 'published', 'yearNote'): w.pop(k, None)
            w.update(f); w['source'] = source
            log.append(('替換', title, f['year'], f['yearBasis']))
        seq.append(wid)
    cur = [w['id'] for w in sorted([w for w in D.works if w['collection'] == COLL], key=lambda w: w['order'])]
    final = list(seq)
    for oid in [i for i in cur if i not in seq]:
        pos = cur.index(oid)
        anchor = next((cur[j] for j in range(pos - 1, -1, -1) if cur[j] in final), None)
        final.insert(final.index(anchor) + 1 if anchor else 0, oid)
    D.reorder(COLL, final)
    D.save()
    for l in log: print(*l)
main()
