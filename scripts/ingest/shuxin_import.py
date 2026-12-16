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


# 無法從標題得日期者（附錄零星信件）：n -> (收信人, 日期, 繫年依據, 說明)
SPECIAL = {
    "1367": ("内山完造", "1933-12", "written", "日期僅知1933年12月（據注釋）"),
    "1440": ("叶绍钧", None, "estimated", "附錄輯佚，年月不詳；據來源為1936年11月《作家》所載挽詩自注，姑繫1936"),
    "1441": ("母亲", "1933-09-29", "written", "信末署九月二十九日，原件殘缺（年份據編者補）"),
    "1442": ("高植", "1933-12-09", "written", "據編者注，寫於1933年12月9日"),
    "1443": ("刘岘", None, "estimated", "附錄輯佚，日期不詳；文中言《引玉集》「已去印」，約在1933年末至1934年初，姑繫1934"),
    "1444": ("钱杏邨", "1935-02-12", "written", "附錄輯佚，兩則；第一則1935年2月12日，第二則1936年4月30日"),
    "1445": ("尤炳圻", "1936-03-04", "written", "附錄輯佚；據《魯迅日記》當寫於1936年3月4日"),
}
EST_YEAR = {"1440": 1936, "1443": 1934}


def clean(line):
    line = line.replace("_虚阁网", "信")
    line = re.sub(r"注释：$", "", line).strip()
    line = re.sub(r"〔\d+〕", "", line)
    return S2T.convert(line).strip()


def main():
    raw = json.load(open("/tmp/shuxin_raw.json", encoding="utf-8"))
    items, bad = [], []
    for r in raw:
        h = parse_head(r["n"], r["head"])
        if not h and r["n"] in SPECIAL:
            who, date, basis, note = SPECIAL[r["n"]]
            y = int(date[:4]) if date else EST_YEAR[r["n"]]
            h = (y, int(date[5:7]) if date else 0, int(date[8:10]) if date and len(date) > 7 else 0, S2T.convert(who), 0)
        if not h:
            bad.append((r["n"], r["head"]))
            continue
        y, mo, d, who, seq = h
        items.append((r, y, mo, d, who, seq))
    if bad:
        print("無法解析（略過）：", bad)
    items.sort(key=lambda t: (t[1], t[2], t[3], t[5], t[0]["n"]))
    rank = {t[0]["n"]: i + 1 for i, t in enumerate(items)}   # 全集內按日期排序
    items = [t for t in items if lo <= t[1] <= hi]


    wpath = os.path.join(ROOT, "data/works.json")
    works = json.load(open(wpath, encoding="utf-8"))
    works = [w for w in works if not (w["collection"] == "shuxin" and lo <= w["year"] <= hi)]
    tdir = os.path.join(ROOT, "data/texts/shuxin")
    os.makedirs(tdir, exist_ok=True)
    existing = [w for w in works if w["collection"] == "shuxin"]
    for r, y, mo, d, who, seq in items:
        wid = "shuxin-" + r["n"]
        sp = SPECIAL.get(r["n"])
        date = f"{y:04d}-{mo:02d}-{d:02d}" if d else (f"{y:04d}-{mo:02d}" if mo else None)
        title = f"致{who}" + (f"（{seq}）" if seq else "")
        w = {
            "id": wid, "title": title, "collection": "shuxin", "vol1938": None, "kind": "書信",
            "order": rank[r["n"]], "year": y, "yearBasis": "written",
            "written": {"date": date, "calendar": "solar",
                        "source": "信末署日" if y >= 1912 else "原署夏曆，1981年版已折公曆"},
            "recipient": who, "group": f"{y}年",
            "source": {"name": "虛閣網（《魯迅全集》1981年版書信正文，已刪注釋）",
                       "url": f"https://www.xuges.com/xdmj/luxun/xin/{r['n']}.htm"},
        }
        if sp:
            w["yearNote"] = sp[3]
            if sp[2] == "estimated":
                w["yearBasis"] = "estimated"
                w.pop("written")
        elif y < 1912:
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
