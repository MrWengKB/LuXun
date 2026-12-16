"""《書信》集（collection=shuxin）各信 ⇄ 日記當日「寄／復某某信」配對。

用法：
  python3 scripts/shuxin_links.py            重新產生 data/review/shuxin-diary-links.json（保留人工已改的 status）
  python3 scripts/shuxin_links.py --serials  對已連結且序號合理的日記句，去掉括號序號（原文存入該日 raw 欄位，可還原）

規則：
  - 魯迅致某人的信，在信末日期當天至後 2 天的日記裡，找「寄／致／發／復＋收信人（含別名）＋…信」的句子。
  - 最近一天且唯一者：同日 high、隔 1–2 天 medium → status=auto（建置時雙向連結）。
  - 同日多筆、或窗內有多個候選 → low → status=pending（不連，待人工改 confirmed／rejected）。
  - 找不到 → status=none，reason 註明（日記缺、無記載等）。
  - 同一句日記不重複配給同一收信人的兩封信（同一句可同時配給「二弟及三弟」兩位收信人）。
  - 日記括號序號：全部保留，只有「成功連結、且序號在同一系列（寄二弟／得二弟／寄三弟…）的遞增序列中不突兀」者才去掉。
人工審閱：把 pending 改為 confirmed（連）或 rejected（不連），重跑不會被覆蓋。
"""
from __future__ import annotations

import datetime
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
REVIEW = os.path.join(DATA, "review", "shuxin-diary-links.json")
LINKING = ("auto", "confirmed")

ALIASES = {
    "許壽裳": ["季巿", "季市", "季茀", "季黻", "季上", "壽裳"],
    "周作人": ["二弟", "起孟", "作人"],
    "周建人": ["三弟", "建人", "喬峰"],
    "錢玄同": ["玄同"],
    "蔡元培": ["蔡先生", "孑民", "元培"],
    "胡適": ["適之"],
    "孫伏園": ["伏園"],
    "宮竹心": ["竹心"],
    "許廣平": ["廣平", "景宋"],
    "母親": ["母親", "家"],
    "韋素園": ["素園"],
    "曹聚仁": ["聚仁"],
    "李霽野": ["霽野"],
    "台靜農": ["靜農", "臺靜農"],
    "鄭振鐸": ["西諦"],
    "增田涉": ["增田"],
    "章廷謙": ["矛塵", "川島"],
    "李霽野": ["季野"],
    "韋叢蕪": ["叢蕪"],
    "錢君匋": ["君匋"],
}
NUM = {c: i for i, c in enumerate("〇一二三四五六七八九")}


def serial_value(t):
    """『廿五』『三十三』『五八』『一〇一』 → int；不合格回 None。"""
    t = t.replace("廿", "二十").replace("卅", "三十")
    if "百" in t:
        a, _, b = t.partition("百")
        base = (NUM.get(a, 1) if a else 1) * 100
        return base + (serial_value(b) or 0) if b else base
    if "十" in t:
        a, _, b = t.partition("十")
        return (NUM[a] if a else 1) * 10 + (NUM[b] if b else 0)
    if all(c in NUM for c in t):
        return int("".join(str(NUM[c]) for c in t))
    return None


def aliases(name):
    al = set()
    for part in re.split(r"[、，和及]", name):          # 「臺靜農、李霽野」
        if not part:
            continue
        al.add(part)
        if len(part) == 3:
            al.add(part[1:])
        al.update(ALIASES.get(part, []))
    return sorted(al, key=len, reverse=True)


def diary_days():
    out = {}
    for f in sorted(glob.glob(os.path.join(DATA, "diary", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            for d in json.load(fh)["days"]:
                out[d["date"]] = d.get("raw") or d["text"]
    return out


def sentences(text):
    return [s for s in re.split(r"[。；]", text) if s]


def sentence_matches(s, name):
    """該句是否為魯迅寄給 name 的信。"""
    for a in aliases(name):
        for m in re.finditer(re.escape(a), s):
            pre = s[max(0, m.start() - 3):m.start()]
            if "代" in pre:        # 代二弟寄…
                continue
            tail = s[m.end():]
            m2 = re.match(r"(?:[及並與和、]?[^，。；信]{0,6})信", tail)
            if not m2:
                continue
            before = s[:m.start()]
            if "得" in before[-4:]:
                # 「得某信……復」：收到來信後回覆
                return "復" in s and not re.search(r"[寄復致託]", before[-6:])
            if re.search(r"[寄復致託]", before[-6:]) or re.match(r"[寄復致託]", s):
                return True
            if re.search(r"[寄復致託]", before):
                return True
    return False


def shift(date, n):
    return (datetime.date.fromisoformat(date) + datetime.timedelta(days=n)).isoformat()


def shuxin_works():
    with open(os.path.join(DATA, "works.json"), encoding="utf-8") as f:
        ws = [w for w in json.load(f) if w["collection"] == "shuxin" and w.get("written")]
    return sorted(ws, key=lambda w: (w["written"]["date"], w["order"]))


def generate():
    days = diary_days()
    old = {}
    if os.path.exists(REVIEW):
        with open(REVIEW, encoding="utf-8") as f:
            for e in json.load(f)["entries"]:
                old[e["id"]] = e
    used = set()
    entries = []
    ws = shuxin_works()
    sameday = {}
    for w in ws:
        sameday.setdefault((w["recipient"], w["written"]["date"]), []).append(w["id"])
    for w in ws:
        date = w["written"]["date"]
        who = w["recipient"]
        lid = w["id"]
        e = {"id": lid, "work": w["id"], "title": w["title"], "recipient": who, "date": date}
        prev = old.get(lid)
        if prev and prev["status"] in ("confirmed", "rejected"):
            e.update({k: prev[k] for k in ("confidence", "reason", "status", "diary")})
            used.update((x["date"], x["sentence"], who) for x in prev["diary"])
            entries.append(e)
            continue
        if len(date) < 10:
            e.update(confidence="none", reason="僅知年月，無法配對", status="none", diary=[])
            entries.append(e)
            continue
        if date < "1912-05-05":
            e.update(confidence="none", reason="日記始於1912年5月", status="none", diary=[])
            entries.append(e)
            continue
        found = None
        for off in (0, 1, 2):
            d = shift(date, off)
            cands = [s for s in sentences(days.get(d, "")) if sentence_matches(s, who) and (d, s, who) not in used]
            if cands:
                found = (off, d, cands)
                break
        if not found:
            hasdiary = any(shift(date, o) in days and days[shift(date, o)] for o in (0, 1, 2))
            e.update(confidence="none", reason="日記無相應記載" if hasdiary else "日記該日缺（未錄入或原稿佚）",
                     status="none", diary=[])
        else:
            off, d, cands = found
            diary = [{"date": d, "sentence": s} for s in cands]
            sib = sameday[(who, date)]
            if len(sib) > 1 and len(cands) == len(sib):
                one = cands[sib.index(lid)]
                e.update(confidence="medium", reason="同日數信，依序對應日記各句",
                         status="auto", diary=[{"date": d, "sentence": one}])
                used.add((d, one, who))
            elif len(cands) == 1:
                conf = "high" if off == 0 else "medium"
                e.update(confidence=conf, reason="同日記載" if off == 0 else f"日記記於信末日期後 {off} 天",
                         status="auto", diary=diary)
                used.add((d, cands[0], who))
            else:
                e.update(confidence="low", reason="同日多筆，無法判定", status="pending", diary=diary)
        entries.append(e)
    cnt = {}
    for e in entries:
        cnt[e["status"]] = cnt.get(e["status"], 0) + 1
    out = {
        "_說明": "《書信》集各信⇄日記配對審閱清單。auto/confirmed 建置時建立雙向連結；pending 待人工（改 confirmed 或 rejected）；"
                 "none 找不到對應記載；rejected 不連。重跑 scripts/shuxin_links.py 保留人工已定項。",
        "counts": cnt, "entries": entries,
    }
    os.makedirs(os.path.dirname(REVIEW), exist_ok=True)
    with open(REVIEW, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return cnt


def load_links():
    if not os.path.exists(REVIEW):
        return []
    with open(REVIEW, encoding="utf-8") as f:
        es = json.load(f)["entries"]
    return [e for e in es if e["status"] in LINKING and e["diary"]]


# ---- 日記括號序號 ----------------------------------------------------------
SER = re.compile(r"（([〇一二三四五六七八九十廿卅百]+)）$")


def series_key(s):
    m = re.search(r"二弟|三弟|家信|家", s)
    if not m:
        return None
    d = "得" if re.search(r"得[^，]*信", s) and not re.match(r"[^，]*寄", s) else "寄"
    return d + m.group(0)[:2]


def serial_ok():
    """回傳 {(date, sentence): True} —— 序號在其系列中不突兀者。"""
    pts = {}
    for f in sorted(glob.glob(os.path.join(DATA, "diary", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            for d in json.load(fh)["days"]:
                for s in sentences(d.get("raw") or d["text"]):
                    m = SER.search(s)
                    if not m:
                        continue
                    v = serial_value(m.group(1))
                    k = series_key(s)
                    if v is not None and k:
                        pts.setdefault(k, []).append((d["date"], s, v))
    ok = {}
    for k, lst in pts.items():
        for i, (dt, s, v) in enumerate(lst):
            lo = lst[i - 1][2] if i else 0
            hi = lst[i + 1][2] if i + 1 < len(lst) else 10 ** 6
            if lo <= v <= hi and v - lo <= 12:
                ok[(dt, s)] = True
    return ok


def apply_serials():
    ok = serial_ok()
    todo = {}
    for e in load_links():
        for x in e["diary"]:
            if SER.search(x["sentence"]) and ok.get((x["date"], x["sentence"])):
                todo.setdefault(x["date"], set()).add(x["sentence"])
    changed = 0
    for f in sorted(glob.glob(os.path.join(DATA, "diary", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            data = json.load(fh)
        dirty = False
        for d in data["days"]:
            sset = todo.get(d["date"])
            if not sset:
                continue
            base = d.get("raw") or d["text"]
            new = base
            for s in sset:
                new = new.replace(s, SER.sub("", s), 1)
            if new != d["text"]:
                d["raw"] = base
                d["text"] = new
                dirty = True
                changed += 1
        if dirty:
            with open(f, "w", encoding="utf-8") as fh:
                json.dump(data, fh, ensure_ascii=False, indent=0)
                fh.write("\n")
    return changed


if __name__ == "__main__":
    if "--serials" in sys.argv:
        print("去序號日數：", apply_serials())
    else:
        print(generate())
