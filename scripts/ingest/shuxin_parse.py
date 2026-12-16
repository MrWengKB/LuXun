"""解析虛閣網（xuges.com）魯迅書信頁 → /tmp/shuxin.json
只取信件正文；刪除 1981 年版注釋（〔n〕 起首的段落）與正文內的注號〔n〕。
用法：python3 shuxin_parse.py <已抓取頁面目錄>
"""
import re, sys, os, json, glob, html
import opencc
S2T = opencc.OpenCC("s2t")
src = sys.argv[1] if len(sys.argv) > 1 else "/tmp/xuges"
out = []
for p in sorted(glob.glob(os.path.join(src, "[0-9][0-9][0-9][0-9].htm"))):
    n = os.path.basename(p)[:4]
    if n == "0000":
        continue
    t = open(p, "rb").read().decode("gb18030", "replace")
    title = re.search(r"<title>(.*?)</title>", t, re.S).group(1)
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    t = re.sub(r"<br\s*/?>|</p>|</div>|</h\d>", "\n", t, flags=re.I)
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    lines = [l.strip(" \u3000\t\r\xa0") for l in t.split("\n")]
    lines = [l for l in lines if l]
    ni = next(i for i, l in enumerate(lines) if re.sub(r"[\s\u3000]", "", l).startswith("虚阁网>"))
    head = lines[ni + 1]
    rest = lines[ni + 2:]
    body, notes = [], []
    seen_note = False
    for l in rest:
        if l.startswith("虚阁网(Xuges") or l.startswith("上一页"):
            break
        if re.match(r"^〔\d+〕", l):
            seen_note = True
        (notes if seen_note else body).append(l)
    out.append({"n": n, "title": title.split("_")[0], "head": head, "body": body, "nnotes": len(notes)})
json.dump(out, open("/tmp/shuxin_raw.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(out))
