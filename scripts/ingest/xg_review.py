"""列出新增篇目中「一簡多繁」高風險字的上下文，供人工核對。用法：xg_review.py id1 id2 ...（或 --all-new）"""
import sys, os, re, json, subprocess
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
def main(ids):
    w = {x['id']: x for x in json.load(open(R + '/data/works.json', encoding='utf-8'))}
    seen = {}
    for i in ids:
        t = re.sub(r'<[^>]+>', '', open(f'{R}/data/texts/{w[i]["collection"]}/{i}.html', encoding='utf-8').read())
        for m in re.finditer('[範餘鍾臺台髮乾幹徵曆隻鬥麪麵係繫覆複製后嚮於]', t):
            c = m.group()
            ctx = t[max(0, m.start() - 4):m.end() + 4].replace('\n', '')
            seen.setdefault(c, []).append((i, ctx))
    for c, l in seen.items():
        print(f'== {c} ({len(l)})')
        for i, ctx in l[:int(os.environ.get("N", "12"))]: print('  ', i[-8:], ctx)
if __name__ == '__main__': main(sys.argv[1:])
