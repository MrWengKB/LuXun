"""全站比對：站上每篇對本庫同名篇目，找出（a）本庫沒有、（b）本庫正文明顯短於站上（疑為殘稿）者。需已抓取快取。"""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(__file__))
import xg_lib as L, xuges
SECS = sys.argv[1:] or ['nahan','ph','gsxb','yc','zhxs','eyj','exj','fen','hbwx','hgj','hgjxb','hgjxbb','jwj','jwjsy','jwjsybb','nqbd','qjt','qjt2','qjt3','qjt4','rf','sxj','wzys','zfyt','xssl','xsbq','hwx','sj']
W = json.load(open(L.R + '/data/works.json', encoding='utf-8'))
def nk(t): return L.norm(re.sub(r'[（(][^）)]*[）)]$', '', t))
byn = {}
for w in W: byn.setdefault(L.norm(w['title']), []).append(w)
res = {'missing': [], 'short': []}
for sec in SECS:
    try: ix = xuges.index(sec)
    except Exception: continue
    for h, n, sp in ix:
        if not os.path.exists(f'{xuges.CACHE}/{sec}_{sp[-1]}'): continue
        t, ps, notes = L.fetch_item(sec, sp)
        site = L.conv(''.join(ps)); sl = len(re.sub(r'\s', '', site))
        cands = byn.get(L.norm(n)) or byn.get(L.norm(L.conv(n))) or []
        if not cands:
            res['missing'].append((sec, h, n, sl)); continue
        best = max(cands, key=lambda w: len(L.ours_text(w['collection'], w['id'])))
        o = L.ours_text(best['collection'], best['id']); ol = len(re.sub(r'\s', '', o))
        if sl > 60 and ol < 0.6 * sl:
            res['short'].append((sec, h, n, sl, best['id'], ol, round(L.containment(o, site), 2) if ol > 8 else None))
json.dump(res, open('/tmp/scan.json', 'w'), ensure_ascii=False, indent=1)
print('站上有、本庫無同名：', len(res['missing']))
for r in res['missing']: print('  ', r)
print('本庫正文短於站上六成：', len(res['short']))
for r in res['short']: print('  ', r)
