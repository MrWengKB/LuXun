"""抓取繁中維基百科〈魯迅〉條目（zh-tw 字詞轉換），擷取小傳所需小節為純文本，寫入 data/xiaozhuan.json。

收：導言與「生平」「著作」「語文素養」「寫作目的」「愛好」「思想傾向和政治觀點」「曾用筆名」；
不收：「評價」「言論爭議」，以及「相關」及其以下各節。
純文本：去連結、註釋標記、圖片、側欄、提示框與裝飾引文框。

用法：python3 scripts/fetch_xiaozhuan.py [已存 API JSON 路徑]   （維基 API 限流時可先存檔再讀入）
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.request

from bs4 import BeautifulSoup, NavigableString

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = ("https://zh.wikipedia.org/w/api.php?action=parse&page=%E9%B2%81%E8%BF%85&prop=text|revid"
       "&variant=zh-tw&format=json&formatversion=2")
SKIP = {"評價", "言論爭議", "相關"}  # 遇到「相關」即停（其後各節皆不收）
STOP = "相關"
SKIP_CLASS = {"mw-heading", "toc", "hatnote", "side-box", "quotebox", "infobox", "thumb", "navbox", "reflist"}


def fetch() -> dict:
    req = urllib.request.Request(API, headers={"User-Agent": "luxun-site-builder/1.0 (static site)"})
    for i in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception:  # 429 限流：退避重試
            time.sleep(40)
    sys.exit("維基 API 抓取失敗")


def clean(node) -> str:
    for t in node.find_all(["sup", "style", "figure", "link", "script"]):
        t.decompose()
    for t in node.find_all(class_=re.compile(r"^(mw-editsection|reference)")):
        t.decompose()
    txt = node.get_text("", strip=False)
    txt = re.sub(r"\s+", " ", txt).strip()
    txt = re.sub(r"\s*([，。、；：？！）」』])", r"\1", txt)      # 標點前不留空格
    txt = re.sub(r"([（「『])\s+", r"\1", txt)
    txt = re.sub(r"(?<=[㐀-鿿，。、；：！？）」』”]) (?=[㐀-鿿（「『“])", "", txt)  # 中文間空格
    return txt


def li_items(ul) -> list:
    out = []
    for li in ul.find_all("li", recursive=False):
        sub = [clean_copy for clean_copy in []]
        kids = li.find_all(["ul", "ol"], recursive=False)
        sublists = [li_items(k) for k in kids]
        for k in kids:
            k.extract()
        item = {"t": clean(li)}
        if sublists:
            item["sub"] = [x for s in sublists for x in s]
        out.append(item)
    return out


def blocks_of(c, warn):
    if c.name == "p":
        t = clean(c)
        return [{"k": "p", "t": t}] if t else []
    if c.name == "blockquote":
        t = clean(c)
        return [{"k": "q", "t": t}] if t else []
    if c.name in ("ul", "ol"):
        return [{"k": "ul", "items": li_items(c)}]
    if c.name == "table" and "cquote" in c.get("class", []):
        t = clean(c).strip("“ ")
        t = re.sub(r"\s*”\s*(——.*)$", r"\1", t)  # 引文末的出處接在句後
        return [{"k": "q", "t": t}] if t else []
    if c.name == "dl":
        warn.append("dl")
        return []
    return []


def main():
    if len(sys.argv) > 1:
        d = json.load(open(sys.argv[1], encoding="utf-8"))
    else:
        d = fetch()
    p = d["parse"]
    soup = BeautifulSoup(p["text"], "html.parser")
    root = soup.find("div", class_="mw-parser-output")
    sections = [{"h": None, "lv": 1, "blocks": []}]
    warn = []
    stop = False
    for c in root.children:
        if getattr(c, "name", None) is None:
            continue
        cls = set(c.get("class", []))
        if c.name == "div" and "mw-heading" in cls:
            lv = int(re.search(r"mw-heading(\d)", " ".join(cls)).group(1))
            h = re.sub(r"\[編輯\]$", "", c.get_text(strip=True)).strip()
            if lv == 2:
                stop = h == STOP
                skip = h in SKIP
            if stop:
                break
            sections.append({"h": h, "lv": lv, "blocks": [], "skip": skip if lv == 2 else sections[-1].get("skip", False)})
            if lv == 2:
                cur_skip = skip
            continue
        if c.name in ("style", "link") or cls & SKIP_CLASS:
            continue
        sec = sections[-1]
        if sec.get("skip") or sec["h"] is None and c.name == "table":
            continue
        sec["blocks"] += blocks_of(c, warn)
    # 導言：第一節無標題的段落（目次之前）；去掉「skip」節，與空節（只剩標題的父節保留）
    out = [s for s in sections if not s.get("skip") and s["h"] != "其他文集"]  # 其他文集只是書目清單，不收
    for s in out:
        s.pop("skip", None)
    # 曾用筆名：以頓號列出的長段，維持原樣
    doc = {"source": "https://zh.wikipedia.org/zh-tw/%E9%B2%81%E8%BF%85", "title": "魯迅", "revid": p["revid"],
           "fetched": time.strftime("%Y-%m-%d"), "sections": out}
    with open(os.path.join(ROOT, "data", "xiaozhuan.json"), "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    print("revid", p["revid"], "節", len(out), "警告", warn)
    for s in out:
        print("  " * (s["lv"] - 1), s["h"], len(s["blocks"]), sum(len(b.get("t", "")) for b in s["blocks"]))


if __name__ == "__main__":
    main()
