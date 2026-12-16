"""對所有取自虛閣網的篇目套用 xg_lib.REPL 修正（可重跑）。"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import xg_lib as L
D = L.Data(); n = 0
for w in D.works:
    if not w.get('source', {}).get('name', '').startswith('虛閣'): continue
    p = f'{L.R}/data/texts/{w["collection"]}/{w["id"]}.html'
    t = open(p, encoding='utf-8').read(); t2 = t
    for a, b in L.REPL: t2 = t2.replace(a, b)
    if t2 != t: open(p, 'w', encoding='utf-8').write(t2); n += 1
print('修正', n, '篇')
