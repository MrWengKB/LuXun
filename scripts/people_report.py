# -*- coding: utf-8 -*-
"""產生人物統計提案 Markdown。用法：python3 scripts/people_report.py 輸出路徑"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import people_count as pc
pe, days = pc.load(); res = pc.scan(pe, days)
def row(i, p):
    r = res[p['id']]; ds = r['days']
    al = '、'.join(f'{a}{n}' for a, n in r['alias'].most_common())
    fl = ' ⚠待查' if p['note'].startswith('待查') else (' ⚠' + p['note'] if p['note'] and p['cat'] == 'fr' else '')
    return f"| {i} | {p['name']}{fl} | {r['n']} | {len(ds)} | {ds[0] if ds else '—'} | {ds[-1] if ds else '—'} | {al} |"
H = "| # | 人物 | 出現次數 | 日數 | 首見 | 末見 | 別名（各次數） |\n|---|---|---|---|---|---|---|\n"
kin = sorted([p for p in pe if p['cat'] == 'kin'], key=lambda p: -res[p['id']]['n'])
fr = sorted([p for p in pe if p['cat'] == 'fr'], key=lambda p: -res[p['id']]['n'])
inn = [p for p in fr if res[p['id']]['n'] >= 30]
out = "# 魯迅人物頁：日記人名統計與擬入選名單（待確認）\n\n"
out += f"範圍：1912–1936 日記（data/diary，共 {len(days)} 日條目；1922 年僅存 76 日斷片，1936 年止於 10 月）。「出現次數」＝別名在日記正文出現次數（較長別名優先，如「二弟婦」不重複算「二弟」；《母親》書名、內山書店、丸善書店已遮蔽；「景宋本」之類版本名不算許廣平）。\n\n"
out += f"## 門檻建議\n\n朋友（非親人）出現 ≥30 次：**{len(inn)} 人**；≥50 次：{sum(res[p['id']]['n'] >= 50 for p in fr)} 人；≥100 次：{sum(res[p['id']]['n'] >= 100 for p in fr)} 人。建議採 ≥30。親人不受門檻限制。\n\n## 親人（擬全收）\n\n" + H + "\n".join(row(i + 1, p) for i, p in enumerate(kin))
out += "\n\n## 朋友（出現 ≥30 次，依次數排序）\n\n" + H + "\n".join(row(i + 1, p) for i, p in enumerate(inn))
out += "\n\n## 未達 30 次（不收，供參考）\n\n" + H + "\n".join(row(i + 1, p) for i, p in enumerate([p for p in fr if res[p['id']]['n'] < 30]))
open(sys.argv[1], 'w', encoding='utf-8').write(out + "\n")
print(len(inn))
