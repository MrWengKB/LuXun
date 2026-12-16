"""把 shuxin_parse.py 的結果（/tmp/shuxin_raw.json）寫入 data/：
  data/texts/shuxin/shuxin-NNNN.html、data/works.json、data/collections.json

用法：python3 shuxin_import.py <起年> <迄年>     例：1904 1923
可重跑：只覆蓋該年份範圍內的 shuxin 作品。
來源：虛閣網 xuges.com 所載《魯迅全集》（1981 年版）書信正文；只取正文，刪除注釋與注號〔n〕，簡體以 OpenCC s2t 轉繁。
"""
import json, os, re, sys
import opencc

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S2T = opencc.OpenCC("s2t")
lo, hi = int(sys.argv[1]), int(sys.argv[2])

# 來源頁標題日期有誤者（依日記或上下文訂正）
FIX = {
    "0015": "1918年1月4日致许寿裳",
    "0079": "1925年4月8日致赵其文",
    "0110": "1926年7月30日致章廷谦",
    "0537": "1933年11月15日①致徐懋庸",
    "0652": "1934年4月30日致曹聚仁",
}
CN = "①②③④⑤⑥⑦⑧⑨"


def parse_head(n, head):
    head = FIX.get(n, head)
    head = re.sub(r"〔\d+〕", "", head).strip()
    head = re.sub(r"年月日(\d{1,2}月)", r"年\1", head)
    m = re.match(r"^(\d{4})年(\d{1,2})月(\d{1,2})日(①|②|③|④|⑤|⑥)?致(.+?)(\d)?$", head)
    if not m:
        return None
    y, mo, d, circ, who, tail = m.groups()
    seq = (CN.index(circ) + 1) if circ else (int(tail) if tail else 0)
    return int(y), int(mo), int(d), S2T.convert(who.strip()), seq


def clean(line):
    line = re.sub(r"〔\d+〕", "", line)
    return S2T.convert(line).strip()


def main():
    raw = json.load(open("/tmp/shuxin_raw.json", encoding="utf-8"))
    items, bad = [], []
    for r in raw:
        h = parse_head(r["n"], r["head"])
        if not h:
            bad.append((r["n"], r["head"]))
            continue
        y, mo, d, who, seq = h
        if not lo <= y <= hi:
            continue
        items.append((r, y, mo, d, who, seq))
    if bad:
        print("無法解析（略過）：", bad)
    items.sort(key=lambda t: (t[1], t[2], t[3], t[5], t[0]["n"]))

    wpath = os.path.join(ROOT, "data/works.json")
    works = json.load(open(wpath, encoding="utf-8"))
    works = [w for w in works if not (w["collection"] == "shuxin" and lo <= w["year"] <= hi)]
    tdir = os.path.join(ROOT, "data/texts/shuxin")
    os.makedirs(tdir, exist_ok=True)
    existing = [w for w in works if w["collection"] == "shuxin"]
    for r, y, mo, d, who, seq in items:
        wid = "shuxin-" + r["n"]
        date = f"{y:04d}-{mo:02d}-{d:02d}"
        title = f"致{who}" + (f"（{seq}）" if seq else "")
        w = {
            "id": wid, "title": title, "collection": "shuxin", "vol1938": None, "kind": "書信",
            "order": int(r["n"]), "year": y, "yearBasis": "written",
            "written": {"date": date, "calendar": "solar",
                        "source": "信末署日" if y >= 1912 else "原署夏曆，1981年版已折公曆"},
            "recipient": who, "group": f"{y}年",
            "source": {"name": "虛閣網（《魯迅全集》1981年版書信正文，已刪注釋）",
                       "url": f"https://www.xuges.com/xdmj/luxun/xin/{r['n']}.htm"},
        }
        if y < 1912:
            w["yearNote"] = "原信署夏曆，已據1981年版所折公曆繫年"
        works.append(w)
        body = [clean(l) for l in r["body"] if l.strip()]
        html = "\n".join(f"<p>{l}</p>" for l in body)
        open(os.path.join(tdir, wid + ".html"), "w", encoding="utf-8").write(html + "\n")
    json.dump(works, open(wpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    cpath = os.path.join(ROOT, "data/collections.json")
    colls = json.load(open(cpath, encoding="utf-8"))
    if not any(c["id"] == "shuxin" for c in colls):
        colls.append({
            "id": "shuxin", "title": "書信", "vol1938": None, "order": 34,
            "intro": "魯迅書信。1938年版全集除《兩地書》外未收書信；本集據《魯迅全集》（1981年版）書信正文錄入（虛閣網），"
                     "已刪去注釋與注號，簡體轉繁體。已見於各集及《兩地書》者不重複。按公曆日期逐封排列並繫年，"
                     "1912年以前原署夏曆者已折公曆。",
        })
        json.dump(colls, open(cpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(items), "封寫入", lo, "-", hi, "；shuxin 共", len([w for w in works if w['collection'] == 'shuxin']))


main()
