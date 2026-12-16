"""書信（《兩地書》各信）⇄ 日記當日「寄／得某某信」配對。

用法：python3 scripts/letter_links.py   重新產生 data/review/letter-diary-links.json
      （保留人工已改的 status；新項目依規則給預設值）

目前站內只有《兩地書》有逐信頁面（集一 3 信、集二 12 信；集三為整篇 OCR，尚無法分信）。
《書信》各集尚未入庫；魯迅致周作人、周建人等家信不在站內，無頁面可連。

信心等級（confidence）：
  high    同日記載，或日記註明「某日發」與信末日期相符
  medium  日記記在信末日期之後 1–2 天（寄信隔日入記），且該範圍內僅一個候選
  low     候選不唯一或無候選
status：high / medium → auto（建置時加連結）；low → pending（不連，待人工）。
人工審閱：把 pending 改為 confirmed（連）或 rejected（不連）；不會被重新產生覆蓋。
"""
from __future__ import annotations

import datetime
import glob
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
REVIEW = os.path.join(DATA, "review", "letter-diary-links.json")
LINKING = ("auto", "confirmed")

# (作品 id, 信號, 寄信人, 日期, 日期依據)
LETTERS = [
    ("liangdishu-001", "一", "許廣平", "1925-03-11", "信末『十一，三，十四年』"),
    ("liangdishu-001", "二", "魯迅", "1925-03-11", "答第一信，內文『今天收到來信』；日期取自《兩地書》原書，站內正文未附"),
    ("liangdishu-001", "三", "許廣平", "1925-03-15", "日期取自《兩地書》原書，站內正文未附"),
    ("liangdishu-002", "三六", "魯迅", "1926-09-04", "信末『九月四日夜』"),
    ("liangdishu-002", "三七", "許廣平", "1926-09-06", "信末『六日下午三時』"),
    ("liangdishu-002", "三八", "許廣平", "1926-09-08", "信末『九月八日』"),
    ("liangdishu-002", "三九", "許廣平", "1926-09-12", "信末『九月十二晚』"),
    ("liangdishu-002", "四〇", "魯迅", "1926-09-11", "明信片，署『九，十一』"),
    ("liangdishu-002", "四一", "魯迅", "1926-09-14", "信末『九月十四日午』"),
    ("liangdishu-002", "四二", "魯迅", "1926-09-20", "信末『九月二十日下午』"),
    ("liangdishu-002", "四三", "魯迅", "1926-09-22", "信末『九月二十二日下午』"),
    ("liangdishu-002", "四五", "許廣平", "1926-09-18", "信末『九月十八晚』"),
    ("liangdishu-002", "四六", "魯迅", "1926-09-26", "信末『九月二十六日晚』"),
    ("liangdishu-002", "四七", "許廣平", None, "站內正文截斷，無日期"),
    ("liangdishu-003", "一一四", "許廣平", "1929-05-14", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一一五", "許廣平", "1929-05-16", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一一六", "魯迅", "1929-05-15", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一一七", "魯迅", "1929-05-17", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一一八", "魯迅", "1929-05-21", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一一九", "許廣平", "1929-05-17", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一二〇", "許廣平", "1929-05-17", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一二一", "魯迅", "1929-05-22", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一二二", "魯迅", "1929-05-23", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一二三", "許廣平", "1929-05-19", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一二四", "許廣平", "1929-05-20", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一二五", "魯迅", "1929-05-25", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一二六", "魯迅", "1929-05-26", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一二七", "許廣平", "1929-05-21", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一二八", "魯迅", "1929-05-27", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一二九", "魯迅", "1929-05-29", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一三〇", "許廣平", "1929-05-23", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一三一", "許廣平", "1929-05-24", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一三二", "魯迅", "1929-05-30", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一三三", "許廣平", "1929-05-27", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一三四", "許廣平", "1929-05-28", "信末署日（據虛閣網《兩地書》原書正文）"),
    ("liangdishu-003", "一三五", "魯迅", "1929-06-01", "信末署日（據虛閣網《兩地書》原書正文）"),
]
NAME = r"(?:許)?廣平"
CN = "〇一二三四五六七八九十廿卅"


def _cn_day(n):
    s = "零一二三四五六七八九十"
    if n <= 10:
        return s[n]
    if n < 20:
        return "十" + s[n - 10]
    if n == 20:
        return "二十"
    if n < 30:
        return "二十" + s[n - 20]
    return "三十" + (s[n - 30] if n > 30 else "")


def _diary_days():
    out = {}
    for f in sorted(glob.glob(os.path.join(DATA, "diary", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            for d in json.load(fh)["days"]:
                out[d["date"]] = d["text"]
    return out


def _sentences(text):
    return [s for s in re.split(r"[。；]", text) if s]


def _find(days, date, verb):
    """該日記中 verb（寄/得/復）廣平信的句子。"""
    res = []
    for s in _sentences(days.get(date, "")):
        if re.search(verb + r"[^，、]{0,3}" + NAME + r"信", s) or re.search(NAME + r"信", s) and re.search(verb, s):
            res.append(s)
    return res


def _shift(date, n):
    return (datetime.date.fromisoformat(date) + datetime.timedelta(days=n)).isoformat()


def match(days, sender, date):
    if date is None:
        return [], "low", "無日期，不配對"
    verb = "[寄復]" if sender == "魯迅" else "得"
    if sender == "魯迅":
        for off, conf in ((0, "high"), (1, "medium"), (2, "medium")):
            d = _shift(date, off)
            ss = _find(days, d, verb)
            if len(ss) == 1:
                return [{"date": d, "sentence": ss[0]}], conf, "同日記載" if off == 0 else f"日記記於信末日期後 {off} 天"
            if len(ss) > 1:
                return [{"date": d, "sentence": s} for s in ss], "low", "同日多筆，無法判定"
        return [], "low", "日記該段時間無『寄廣平信』"
    day = int(date[8:])
    cands = []
    for off in range(0, 9):
        d = _shift(date, off)
        for s in _find(days, d, "得"):
            cands.append((off, d, s))
    mine, other = [], []
    for c in cands:
        sent = _fa_days(c[2])
        if sent is None:
            mine.append(c)          # 日記未註明發信日
        elif day in sent:
            mine.append((c[0], c[1], c[2], True))
        else:
            other.append(c)         # 註明了別日發出，排除
    exact = [c for c in mine if len(c) == 4]
    if len(exact) == 1:
        o, d, s, _ = exact[0]
        return [{"date": d, "sentence": s}], "high", "日記註明『%d日發』與信末日期相符" % day
    near = [c for c in mine if len(c) == 3 and c[0] <= 2]
    if len(near) == 1 and not exact:
        o, d, s = near[0]
        return [{"date": d, "sentence": s}], ("high" if o == 0 else "medium"), ("同日記載" if o == 0 else f"唯一候選，日記記於信末日期後 {o} 天")
    return [{"date": d, "sentence": s} for o, d, s in [c[:3] for c in mine]], "low", "候選不唯一或無候選"


_NUM = {c: i for i, c in enumerate("零一二三四五六七八九十")}


def _cn_to_int(t):
    t = t.replace("廿", "二十").replace("卅", "三十")
    if t == "十":
        return 10
    if t.startswith("十"):
        return 10 + _NUM[t[1]]
    if "十" in t:
        a, _, b2 = t.partition("十")
        return _NUM[a] * 10 + (_NUM[b2] if b2 else 0)
    return _NUM[t] if t else 0


def _fa_days(sentence):
    """句中『某日發』『六日及八日發』的日期集合；沒有註明則回傳 None。"""
    m = re.search(r"[，、]([^，。]*?)發", sentence)
    if not m:
        return None
    nums = re.findall(r"([廿卅十〇一二三四五六七八九]+)日", m.group(1) + "日" if not m.group(1).endswith("日") else m.group(1))
    return {_cn_to_int(n) for n in nums} or None


def generate():
    days = _diary_days()
    old = {}
    if os.path.exists(REVIEW):
        with open(REVIEW, encoding="utf-8") as f:
            for e in json.load(f)["entries"]:
                old[e["id"]] = e
    entries = []
    for wid, no, sender, date, basis in LETTERS:
        lid = f"{wid}-{no}"
        cands, conf, why = match(days, sender, date)
        status = "auto" if conf in ("high", "medium") else "pending"
        prev = old.get(lid)
        if prev and prev["status"] in ("confirmed", "rejected"):
            status = prev["status"]
            cands = prev["diary"]
        entries.append({
            "id": lid, "work": wid, "label": f"第{no}信", "anchor": f"ldz-{no}",
            "sender": sender, "recipient": "魯迅" if sender != "魯迅" else "許廣平",
            "date": date, "dateBasis": basis, "confidence": conf, "reason": why,
            "status": status, "diary": cands,
        })
    cnt = {}
    for e in entries:
        cnt[e["status"]] = cnt.get(e["status"], 0) + 1
    out = {
        "_說明": "書信⇄日記配對審閱清單。auto/confirmed 建置時建立雙向連結；pending 待人工（改 confirmed 或 rejected）；rejected 不連。重跑 scripts/letter_links.py 保留人工已定項。"
                 "站內目前只有《兩地書》集一、集二的部分信可逐信定位；集三（第一一四至一三五信）已據虛閣網分信；《書信》各集未入庫。",
        "counts": cnt, "entries": entries,
    }
    os.makedirs(os.path.dirname(REVIEW), exist_ok=True)
    with open(REVIEW, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return cnt


def load_links():
    """回傳啟用中的配對：[{id, work, label, anchor, date, diary:[date,…]}]"""
    if not os.path.exists(REVIEW):
        return []
    with open(REVIEW, encoding="utf-8") as f:
        es = json.load(f)["entries"]
    return [e for e in es if e["status"] in LINKING and e["diary"]]


if __name__ == "__main__":
    print(generate())
