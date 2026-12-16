"""批次一：《小說舊聞鈔》據虛閣網補齊缺節，並以站上全文替換維基文庫僅錄片段者。"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import xg_lib as L, xuges
D = L.Data()
COLL = 'xiaoshuojiuwen'
ALIAS = {'剪镫新话剪镫余话': '剪灯新话剪灯余话'}
ours = {L.norm(w['title']): w for w in D.works if w['collection'] == COLL}
ours = {ALIAS.get(k, k): v for k, v in ours.items()}
REPLACE = {'三國志演義', '三遂平妖傳', '西遊記'}
seq = []; added = []; replaced = []
for h, n, sp in xuges.index('xsjw'):
    n = n.replace('（附旧书影像）', '')
    t, ps, notes = L.fetch_item('xsjw', sp)
    title = L.conv(n)
    body = L.para_html([L.conv(p) for p in ps])
    w = ours.get(L.norm(n))
    if w is None:
        rec = {'title': title, 'collection': COLL, 'vol1938': 10, 'kind': '學術', 'order': 0,
               'year': 1926, 'yearBasis': 'edited', 'source': L.src('xsjw', h), 'yearNote': '1926年出版'}
        wid = D.add(rec, body); added.append(title)
    else:
        wid = w['id']
        if title in REPLACE:
            D.write_text(w, body)
            w['source'] = L.src('xsjw', h, '維基文庫僅錄入片段，據虛閣網全文替換')
            replaced.append(title)
    seq.append(wid)
D.reorder(COLL, seq)
D.save()
print('新增', len(added), added); print('替換', replaced)
