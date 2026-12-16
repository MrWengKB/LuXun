"""虛閣網（www.xuges.com/xdmj/luxun/）抓取與解析。每秒不超過一次請求；快取於 /tmp/xg。
只取正文：去掉「【注釋】」以下全部、注號（①②…、〔1〕）、編者按語。"""
import os, re, time, html, urllib.request, urllib.error
BASE = 'https://www.xuges.com/xdmj/luxun/'
CACHE = '/tmp/xg'
_last = [0.0]
def get(path):
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, path.replace('/', '_'))
    if os.path.exists(f):
        return open(f, 'rb').read().decode('gb18030', 'replace')
    dt = time.time() - _last[0]
    if dt < 1.2: time.sleep(1.2 - dt)
    req = urllib.request.Request(BASE + path, headers={'User-Agent': 'Mozilla/5.0 (research; polite 1req/s)'})
    for k in range(4):
        try:
            data = urllib.request.urlopen(req, timeout=30).read(); break
        except urllib.error.HTTPError as e:
            if e.code in (403, 429, 503): raise SystemExit(f'被擋或限流 HTTP {e.code}，停止')
            raise
        except Exception:
            if k == 3: raise
            time.sleep(8 * (k + 1))
    _last[0] = time.time()
    open(f, 'wb').write(data)
    return data.decode('gb18030', 'replace')
def index(sec):
    """[(首頁檔名, 簡體標題, [全部分頁檔名])]"""
    t = get(sec + '/index.htm')
    out = []
    for cell in re.findall(r'<td class="b1">(.*?)</td></tr>', t, re.S):
        links = re.findall(r'<a href="([^"#]+\.htm)">(.*?)</a>', cell, re.S)
        if not links: continue
        h, n = links[0]
        n = re.sub(r'^·', '', html.unescape(re.sub('<[^>]+>', '', n)).strip())
        subs = [x for x, y in links if re.fullmatch(r'\(\d+\)', y.strip())]
        out.append((h, n, [h] + subs))
    return out
CIRC = '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳㉑㉒㉓㉔㉕㉖㉗㉘㉙㉚'
def page(path):
    """回傳 (簡體標題, [段落], 注釋是否存在, 原始注釋文字)"""
    t = get(path)
    m = re.search(r'<td class="t50">(.*?)</td></tr>', t, re.S)
    title = html.unescape(re.sub('<[^>]+>', '', m.group(1))).strip()
    i = m.end()
    j = t.find('<td class="zhx"', i)
    b = t[i:j]
    b = b.split('</td></tr>\n<tr><td><hr />')[0]
    b = re.sub(r'<span class="zs">[^<]*</span>', '', b)
    b = b.replace('\r', '')
    notes = ''
    k = b.find('【注释】')
    if k >= 0: b, notes = b[:k], b[k:]
    b = re.sub(r'<[^>]+>', lambda m: m.group(0) if re.match(r'<br', m.group(0)) else '', b)
    b = re.sub(r'(?<=[\u3000-\u9fff，。、；：！？」』）])\s*\n\s*(?=[\u3000-\u9fff，。、；：！？「『（])', '', b)   # 原始碼硬換行：中文間直接接上
    b = re.sub(r'\s*\n\s*', ' ', b)                                                                        # 其餘（拉丁字母旁）換成空格
    b = html.unescape(b)
    paras = []
    for blk in re.split(r'(?:<br\s*/?>\s*){2,}', b):
        lines = [x.strip().strip('\u3000').strip() for x in re.split(r'<br\s*/?>', blk)]
        lines = [x for x in lines if x]
        if lines: paras.append('\n'.join(lines))
    return title, paras, bool(notes), notes
