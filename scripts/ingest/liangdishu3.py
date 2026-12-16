"""《兩地書》第三集（第一一三至一三五信）：據虛閣網（1933年原書正文），取代整篇 OCR 初稿，逐信分節。
只取信件正文；刪除注釋（①②… 起首的段落）與正文注號；簡體以 OpenCC s2t 轉繁。
用法：python3 liangdishu3.py   （先把 lds/113–135.htm 抓到 /tmp/lds/）
"""
import html, re, json, sys, os
import opencc
S2T = opencc.OpenCC("s2t")
CIRC = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
STRIP = " 　\xa0\r\t"


def get(n):
    t = open(f"/tmp/lds/{n:03d}.htm", "rb").read().decode("gb18030", "replace")
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    t = re.sub(r"<br\s*/?>|</p>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    l = [x.strip(STRIP) for x in t.split("\n")]
    l = [x for x in l if x]
    no = l[2]
    body = []
    for x in l[3:]:
        if x.startswith("虚阁网(Xuges") or x.startswith("上一页"):
            break
        if x.startswith("【注释】") or x[0] in CIRC:
            break
        body.append(x)
    return no, body


if __name__ == "__main__":
    out = []
    for n in range(113, 136):
        no, body = get(n)
        out.append({"n": n, "no": S2T.convert(no), "body": body})
    json.dump(out, open("/tmp/lds3.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for o in out:
        print(o["n"], o["no"], "|", o["body"][0], "|", o["body"][-1])


# 第一一四至一三五信：寄信人與日期（信末署；一一八、一二六信據文末「以上…日寫」）
LETTERS3 = {
    "一一四": ("許廣平", "1929-05-14"), "一一五": ("許廣平", "1929-05-16"), "一一六": ("魯迅", "1929-05-15"),
    "一一七": ("魯迅", "1929-05-17"), "一一八": ("魯迅", "1929-05-21"), "一一九": ("許廣平", "1929-05-17"),
    "一二〇": ("許廣平", "1929-05-17"), "一二一": ("魯迅", "1929-05-22"), "一二二": ("魯迅", "1929-05-23"),
    "一二三": ("許廣平", "1929-05-19"), "一二四": ("許廣平", "1929-05-20"), "一二五": ("魯迅", "1929-05-25"),
    "一二六": ("魯迅", "1929-05-26"), "一二七": ("許廣平", "1929-05-21"), "一二八": ("魯迅", "1929-05-27"),
    "一二九": ("魯迅", "1929-05-29"), "一三〇": ("許廣平", "1929-05-23"), "一三一": ("許廣平", "1929-05-24"),
    "一三二": ("魯迅", "1929-05-30"), "一三三": ("許廣平", "1929-05-27"), "一三四": ("許廣平", "1929-05-28"),
    "一三五": ("魯迅", "1929-06-01"),
}


def write():
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    data = json.load(open("/tmp/lds3.json", encoding="utf-8"))
    parts = []
    for o in data:
        if o["no"] not in LETTERS3:
            continue
        parts.append(f'<h2>{o["no"]}</h2>')
        for l in o["body"]:
            l = re.sub("[" + CIRC + "]", "", l)
            parts.append("<p>" + S2T.convert(l).strip() + "</p>")
        parts.append("")
    open(os.path.join(root, "data/texts/liangdishu/liangdishu-003.html"), "w", encoding="utf-8").write("\n".join(parts) + "\n")
    p = os.path.join(root, "data/works.json")
    ws = json.load(open(p, encoding="utf-8"))
    for w in ws:
        if w["id"] == "liangdishu-003":
            w.pop("note", None)
            w["source"] = {"name": "虛閣網（《兩地書》原書正文，已刪注釋）", "url": "https://www.xuges.com/xdmj/luxun/lds/index.htm",
                           "note": "第一一四至一三五信，共22信"}
    json.dump(ws, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(parts), "段；LETTERS3", len(LETTERS3))


if __name__ == "__main__" and "--write" in sys.argv:
    write()
