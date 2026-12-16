"""日記中的篇名（《…》）半自動連到作品。

用法：python3 scripts/diary_links.py   重新產生 data/review/diary-links.json
      （保留人工已改的 status；新出現的項目依規則給預設值）

status 取值：
  auto       規則判定為高信心，建置時直接加連結
  confirmed  人工確認，建置時加連結
  pending    待人工確認，建置時不加連結（規則：同名多篇、書名過於泛用、年份對不上）
  rejected   人工否決，建置時不加連結
人工審閱時，只需把 pending 的 status 改成 confirmed 或 rejected；
同一 entry 有多個 candidates 時，把想用的那個移到第一位（建置取第一個）。

連結對象（依序）：集（整集目錄頁）→ 譯作書目（魯迅所譯單行本）→ 單篇作品。
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
REVIEW = os.path.join(DATA, "review", "diary-links.json")
LINKING = ("auto", "confirmed")
TITLE_RE = re.compile(r"《([^《》]{1,30})》")


def _load(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)


def _norm(s):
    import opencc
    global _T2S
    try:
        _T2S
    except NameError:
        _T2S = opencc.OpenCC("t2s")
    return re.sub(r"[\s《》〈〉]", "", _T2S.convert(s))


def has_text(w):
    return os.path.exists(os.path.join(DATA, "texts", w["collection"], w["id"] + ".html"))


def candidates_index():
    colls = _load("collections.json")
    works = _load("works.json")
    trans = _load("translations.json")
    idx = {}

    def add(title, c):
        idx.setdefault(_norm(re.sub(r"[（(].*?[）)]", "", title)), []).append(c)

    for c in colls:
        add(c["title"], {"type": "collection", "id": c["id"], "title": c["title"],
                         "url": f"works/{c['id']}/index.html", "year": (c.get("published") or {}).get("year")})
    for t in trans:
        add(t["title"], {"type": "translation", "id": t["id"], "title": t["title"],
                         "url": f"works/translations.html#t-{t['id']}", "year": t.get("year")})
    for w in works:
        if has_text(w):
            add(w["title"], {"type": "work", "id": w["id"], "title": w["title"],
                             "url": f"works/{w['collection']}/{w['id']}.html", "year": w.get("year"),
                             "kind": w.get("kind")})
    return idx


def default_status(title, cands, year):
    """規則判定高信心者回傳 auto，其餘 pending。"""
    colls = [c for c in cands if c["type"] == "collection"]
    trs = [c for c in cands if c["type"] == "translation"]
    others = [c for c in cands if c["type"] == "work"]
    if len(cands) == 1:
        c = cands[0]
    elif len(colls) == 1:                      # 集名與同名單篇並存：以集為準
        c = colls[0]
    elif len(trs) == 1 and all(x.get("kind") == "序跋" for x in others):
        c = trs[0]                             # 譯本書名與其序跋同名：連書目
    else:
        return "pending"
    if c["type"] == "collection":
        return "auto"
    gap = abs((c.get("year") or 0) - year)
    n = len(title)
    if c["type"] == "translation":
        return "auto" if (n >= 3 or gap <= 2) else "pending"
    if c.get("kind") == "序跋":
        return "pending"
    return "auto" if (n >= 4 and gap <= 1) else "pending"


def order_candidates(cands):
    rank = {"collection": 0, "translation": 1, "work": 2}
    return sorted(cands, key=lambda c: rank[c["type"]])


def generate():
    idx = candidates_index()
    old = {}
    if os.path.exists(REVIEW):
        for e in _load("review/diary-links.json")["entries"]:
            old[(e["date"], e["title"])] = e
    entries = []
    for f in sorted(glob.glob(os.path.join(DATA, "diary", "*.json"))):
        year = int(os.path.basename(f)[:4])
        for d in _load("diary/" + os.path.basename(f))["days"]:
            seen = set()
            for m in TITLE_RE.finditer(d["text"]):
                title = m.group(1)
                if title in seen:
                    continue
                seen.add(title)
                cands = idx.get(_norm(title))
                if not cands:
                    continue
                cands = order_candidates(cands)
                e = {"date": d["date"], "title": title,
                     "context": d["text"][max(0, m.start() - 14):m.end() + 10],
                     "status": default_status(title, cands, year),
                     "candidates": [{k: v for k, v in c.items() if k in ("type", "id", "title", "url")} for c in cands]}
                o = old.get((d["date"], title))
                if o and o.get("status") in ("confirmed", "rejected"):
                    e["status"] = o["status"]
                    e["candidates"] = o["candidates"] if {c["url"] for c in o["candidates"]} == {c["url"] for c in e["candidates"]} else e["candidates"]
                entries.append(e)
    n = {s: sum(1 for e in entries if e["status"] == s) for s in ("auto", "confirmed", "pending", "rejected")}
    out = {"_說明": "日記篇名連結審閱清單。把 pending 改為 confirmed（連結）或 rejected（不連結）；"
                    "多個 candidates 時，建置取第一個。執行 scripts/diary_links.py 會保留人工已定的 confirmed/rejected。",
           "counts": n, "entries": entries}
    os.makedirs(os.path.dirname(REVIEW), exist_ok=True)
    with open(REVIEW, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    return n


def load_link_map():
    """回傳 {(date, title): url}，只含 status 為 auto／confirmed 者。"""
    if not os.path.exists(REVIEW):
        return {}
    return {(e["date"], e["title"]): e["candidates"][0]["url"]
            for e in _load("review/diary-links.json")["entries"]
            if e["status"] in LINKING and e["candidates"]}


def linkify(text, date, link_map, prefix="../"):
    """把日記文字中已定案的《篇名》換成連結，回傳 Markup。"""
    from markupsafe import Markup, escape
    out, pos = [], 0
    for m in TITLE_RE.finditer(text):
        url = link_map.get((date, m.group(1)))
        if not url:
            continue
        out.append(escape(text[pos:m.start()]))
        out.append(Markup('<a class="title-ref" href="%s%s">%s</a>') % (prefix, url, m.group(0)))
        pos = m.end()
    out.append(escape(text[pos:]))
    return Markup("").join(out)


if __name__ == "__main__":
    print(generate())
