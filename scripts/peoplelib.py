# -*- coding: utf-8 -*-
"""人物：別名表載入、日記人名掃描與統計、日記正文人名連結。

資料：data/people/people.json（手編來源）
  id/name/cat(kin 親人｜fr 朋友｜pending 待確認，不立頁)/aliases/rel/life/ynames/note
  aliases 的項目可為字串，或 {"a":別名,"from":起日,"to":止日,"neg":後接排除正則}
用法：python3 scripts/peoplelib.py   印出出現次數排行
規則：
  - 別名以最長優先匹配；被較長別名（含遮蔽詞）吃掉的字不重複計。
  - 朋友收錄門檻：日記出現 ≥ THRESHOLD 次；親人不受限。
  - 日記正文只替「明確無歧義」的別名加連結（NOLINK 與待查者不連，列入 data/review/people.json）。
"""
from __future__ import annotations

import collections
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THRESHOLD = 30
# 含別名字串、但不是人的詞：先行遮蔽
MASK = ["《母親》", "內山書店", "丸善", "寄野草書屋"]
# 有歧義而不加連結的別名（仍計入統計）：協和＝醫院亦有、子英／子元／雪村／玉生／壽山 常見於他處、季上為異寫
NOLINK = {"協和", "子英", "子元", "雪村", "玉生", "壽山", "季上", "谷青", "和森", "蔡先生", "楊律師", "二弟婦", "三弟婦"}


def load_people():
    with open(os.path.join(ROOT, "data/people/people.json"), encoding="utf-8") as f:
        return json.load(f)


def load_days():
    days = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data/diary/*.json"))):
        with open(f, encoding="utf-8") as fh:
            for x in json.load(fh)["days"]:
                days.append((x["date"], x["text"]))
    return days


class Matcher:
    def __init__(self, people):
        self.amap = {}  # 別名 -> [(pid, from, to, neg)]
        for p in people:
            for a in p["aliases"]:
                r = a if isinstance(a, dict) else {"a": a}
                self.amap.setdefault(r["a"], []).append(
                    (p["id"], r.get("from", ""), r.get("to", "9999-99-99"), r.get("neg")))
        for m in MASK:
            self.amap.setdefault(m, [(None, "", "9999-99-99", None)])
        self.rx = re.compile("|".join(re.escape(a) for a in sorted(self.amap, key=len, reverse=True)))

    def pick(self, alias, date, rest):
        for pid, lo, hi, neg in self.amap[alias]:
            if lo <= date <= hi and not (neg and re.match(neg, rest)):
                return pid
        return None

    def finditer(self, date, text):
        """依序產生 (start, end, alias, pid)；pid 為 None 者是遮蔽詞或條件不符。"""
        for m in self.rx.finditer(text):
            yield m.start(), m.end(), m.group(0), self.pick(m.group(0), date, text[m.end():m.end() + 3])


def scan(people, days):
    mt = Matcher(people)
    res = {p["id"]: {"n": 0, "days": [], "alias": collections.Counter(), "byyear": collections.Counter()} for p in people}
    for d, t in days:
        seen = set()
        for s, e, a, pid in mt.finditer(d, t):
            if pid is None:
                continue
            r = res[pid]
            r["n"] += 1
            r["alias"][a] += 1
            r["byyear"][int(d[:4])] += 1
            if pid not in seen:
                seen.add(pid)
                r["days"].append(d)
    return res


def selected(people, res):
    """立頁名單：親人全收（cat=kin），朋友出現 ≥ THRESHOLD 次（cat=fr）。"""
    return [p for p in people if p["cat"] == "kin" or (p["cat"] == "fr" and res[p["id"]]["n"] >= THRESHOLD)]


_TAG = re.compile(r"(<a\b.*?</a>|<[^>]+>)", re.S)
_BOOK = re.compile(r"《[^《》]*》|〈[^〈〉]*〉")


def link_names(html, date, matcher, linkable, prefix="../people/"):
    """在已跳脫的日記 HTML 中，替可連結人物的別名加連結。已有連結、標籤、《》〈〉之內不動。"""
    out = []
    for i, part in enumerate(_TAG.split(html)):
        if i % 2 or not part:
            out.append(part)
            continue
        pos = 0
        skip = [(m.start(), m.end()) for m in _BOOK.finditer(part)]
        buf = []
        for s, e, a, pid in matcher.finditer(date, part):
            if pid is None or pid not in linkable or a in NOLINK or any(x <= s < y for x, y in skip):
                continue
            buf.append(part[pos:s])
            buf.append('<a class="pn" href="%s%s.html">%s</a>' % (prefix, pid, a))
            pos = e
        buf.append(part[pos:])
        out.append("".join(buf))
    return "".join(out)


def load_bios():
    p = os.path.join(ROOT, "data/people/bios.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}


BIOS = load_bios()


def write_review(people, res):
    """data/review/people.json：待使用者確認的清單。"""
    cnt = lambda p: {"id": p["id"], "name": p["name"], "n": res[p["id"]]["n"], "days": len(res[p["id"]]["days"]),
                     "aliases": dict(res[p["id"]]["alias"].most_common())}
    nolink = []
    for p in people:
        for a, n in res[p["id"]]["alias"].items():
            if a in NOLINK:
                nolink.append({"alias": a, "person": p["name"], "n": n})
    out = {
        "_說明": "人物頁待確認清單。pending＝使用者暫不收入「親人」亦未歸入朋友者；unidentified＝日記中可立頁但身分待查；"
                 "nolink＝有歧義、日記正文不加連結的別名；review＝歸屬待核；below＝朋友未達門檻者。由 python3 scripts/peoplelib.py --review 產生。",
        "threshold": THRESHOLD,
        "pending": [dict(cnt(p), note=p.get("note", "")) for p in people if p["cat"] == "pending"],
        "unidentified": [cnt(p) for p in people if (p.get("note") or "").startswith("待查") and res[p["id"]]["n"] >= THRESHOLD],
        "checked_by_index": [{"name": p["name"], "audit": p["audit"]} for p in people if p.get("audit")],
        "nolink": sorted(nolink, key=lambda x: -x["n"]),
        "review": [
            {"item": "日記「三弟婦」", "note": "1927 年前暫歸羽太芳子，1927 年起歸王蘊如；依日記語境判斷，待核"},
            {"item": "日記「蔡先生」", "note": "歸蔡元培（使用者提供之輔助資料，日記抽查語境相符）；未逐條核對，日記內不加連結"},
            {"item": "李遐卿／李霞卿", "note": "日記兩寫交替、寄得相接（如 1921-06-13 寄李霞卿、次日得李遐卿），已歸併為李遐卿"},
            {"item": "明甫→沈雁冰", "note": "據書信十七封日期逐一對應，已歸併；「保宗」（方保宗）不歸沈雁冰"},
            {"item": "阿芷→葉紫", "note": "據書信十封中八封日期對應，已歸併"},
            {"item": "修甫→黨家斌；楊律師→楊鏗；宋知方→宋崇義；和森→阮和孫；耳耶→聶紺弩", "note": "據日記上下文或書信日期歸併，其中宋知方、耳耶僅單例書信佐證，待核"},
            {"item": "淑卿、季野", "note": "經 2005 年版卷十七人物注釋索引核對：淑卿＝許羨蘇、季野＝李霽野，已歸併（先前日記語境不足以判斷，以索引為準）"},
            {"item": "百度百科", "note": "baike.baidu.com 抓取時回傳安全驗證頁，未繞過；許羨蘇等條目未能讀取"},
            {"item": "「王立峨」", "note": "原誤標；日記只有「廖立峨」「立峨」，已改"},
            {"item": "陳子英／子英", "note": "「子英」單稱暫歸陳子英，日記內只連「陳子英」全名"},
        ],
        "no_source": [dict(cnt(p), note="維基百科（中、日、英）與可讀取來源皆無條目，依規則暫不立頁；百度百科因安全驗證未能讀取，待確認")
                      for p in sorted(people, key=lambda p: -res[p["id"]]["n"])
                      if p["cat"] == "fr" and res[p["id"]]["n"] >= THRESHOLD and p["id"] not in BIOS],
        "below": [dict(cnt(p)) for p in sorted(people, key=lambda p: -res[p["id"]]["n"])
                  if p["cat"] == "fr" and res[p["id"]]["n"] < THRESHOLD],
    }
    with open(os.path.join(ROOT, "data/review/people.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")


if __name__ == "__main__":
    import sys
    ps = load_people()
    res = scan(ps, load_days())
    if "--review" in sys.argv:
        write_review(ps, res)
        raise SystemExit(0)
    for p in sorted(ps, key=lambda p: -res[p["id"]]["n"]):
        r = res[p["id"]]
        print(r["n"], len(r["days"]), p["cat"], p["name"], dict(r["alias"].most_common(4)))
