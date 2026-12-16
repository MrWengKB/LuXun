"""魯迅書帳：把貼入的書帳全文（簡體，data/shuzhang/raw/YYYY.txt）整理成結構化資料 data/shuzhang/YYYY.json（繁體）。

新增年份：把該年全文（含「YYYY年书帐及附录」「鲁迅」標題行）存為 data/shuzhang/raw/YYYY.txt，執行
    python3 scripts/shuzhang.py            # 全部年份
    python3 scripts/shuzhang.py 1929       # 只轉指定年份
再 python3 scripts/build.py。解析不了的行不丟棄，整行放進書目欄並列入 data/review/shuzhang.json。

原則：只切欄、不改字。書名、冊數、價錢、日期、備註各欄相加，與原行去掉空白後逐字相同（tests/test_shuzhang.py 驗證）。
原文的方括號校注、排印疑點一律保留，只在 data/review/shuzhang.json 列出，不擅改。
書目行結構：書名冊數 價錢 日期；日期省略者沿用上一條有日期者（rows 的 md 欄為沿用後的月日，date 欄為原文所寫）。
簡→繁以 OpenCC s2t 逐欄轉換：欄內已含繁體字者（日文書名等）整欄不轉；「着」「著」不動。
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "shuzhang")
sys.path.insert(0, os.path.dirname(__file__))

N = "〇○零一二三四五六七八九十百乙壹"            # 數字（含原文用的「○」「〇」與排印誤字「乙」）
D = "〇○零一二三四五六七八九乙"                # 小數位
BR = r"(?:［[^］]*］|\[[^\]]*\]|〖[^〗]*〗)"
DEC = rf"(?:[{D}]|〔[{D}]〕)"               # 方括號校注
PRICE = rf"(?P<int>(?:见泉|豫约|预约)?(?:〔[{N}]+〕|(?:[{N}](?:{BR})?)+))·(?P<dec>(?:{DEC}{BR}?){{2,3}})"
PRICE2 = rf"(?P<int>(?:见泉|豫约|预约)?(?:〔[{N}]+〕|(?:[{N}](?:{BR})?)+))·(?P<dec>(?:{DEC}{BR}?){{2}})"
SUBT = rf"(?:见泉|豫约|预约)?[{N}]+·[{D}]{{3,4}}"
MONTH = r"(?:正|十[二一乙]|十|[一二三四五六七八九乙])"
DAY = r"(?:[二三]?十[一二三四五六七八九]?|[廿卅][一二三四五六七八九]?|[一二三四五六七八九])"
DATE = rf"[〔〖\[［]?{MONTH}{BR}?月{DAY}{BR}?日[〕〗\]］]?"
DATE_RE = re.compile(DATE)
UNIT = "册枚本卷叶部纸帖张种坐分幅帙函组"
MONTHS = {"正": 1, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10, "十一": 11, "十二": 12, "十乙": 11, "乙": 1}
FOOT = re.compile(r"^(?:书帐)?总计|^本年|^审自|^平均|^平匀|^一年共用")
KANA = re.compile(r"[぀-ヿ]")
PROTECT = "着著范"   # 「着」「著」不動；姓氏「范」不轉「範」
KEEP_OK = "於"   # 簡繁同形的異體，不視為「已是繁體」

_s2t = _t2s = None


def _cc():
    global _s2t, _t2s
    if _s2t is None:
        import opencc
        _s2t, _t2s = opencc.OpenCC("s2t"), opencc.OpenCC("t2s")
    return _s2t, _t2s


def to_trad(s: str) -> str:
    """簡→繁；已含繁體字（或日文假名）的欄整欄不轉；着著不動。"""
    if not s or s.isascii():
        return s
    s2t, t2s = _cc()
    if KANA.search(s):
        return s
    if any(c not in KEEP_OK and t2s.convert(c) != c and s2t.convert(c) == c for c in s):
        # 已含繁體字的欄（原書用字、日文書名）：只逐字轉簡體專用字，不做詞級轉換
        return "".join(c if c in PROTECT else (c if (t2s.convert(c) != c) else s2t.convert(c)) for c in s)
    s = re.sub("(?<=[此判曰])云|云(?=[：，:,])", "\ue001", s)   # 「云」作「說」解的用法，不轉「雲」
    parts = re.split("([" + PROTECT + "\ue001])", s)
    r = "".join(p if p in PROTECT + "\ue001" and len(p) == 1 else s2t.convert(p) for p in parts)
    return r.replace("\ue001", "云")


def _num(s: str) -> int | None:
    s = re.sub(BR, "", s)
    m = re.fullmatch(r"([二三])?十([一二三四五六七八九])?|[廿卅]([一二三四五六七八九])?|([一二三四五六七八九])", s)
    if not m:
        return None
    dg = "零一二三四五六七八九"
    if s[0] in "廿卅":
        return (20 if s[0] == "廿" else 30) + (dg.index(s[1]) if len(s) > 1 else 0)
    if "十" in s:
        a, b = s.split("十")
        return (dg.index(a) if a else 1) * 10 + (dg.index(b) if b else 0)
    return dg.index(s)


def resolve_date(text: str):
    """日期原文 → (月, 日, 是否經方括號校注改讀)。方括號內為編者校正字，替換其前一字（組）。"""
    t = text.strip("〔〕〖〗[]［］")
    m = re.fullmatch(rf"({MONTH})({BR})?月({DAY})({BR})?日", t)
    if not m:
        return None
    mo, mbr, dy, dbr = m.groups()
    fixed = False
    if mbr:
        mo = re.sub(r"[\[\]［］〖〗]", "", mbr)
        fixed = True
    if dbr:
        fixed = True
        inner = re.sub(r"[\[\]［］〖〗]", "", dbr)
        if inner and len(inner) >= 2:
            dy = inner
        elif dy.endswith("十"):
            dy = dy + inner
        elif len(dy) > 1:
            dy = dy[:-1] + inner
        else:
            dy = inner
    mon = MONTHS.get(mo)
    day = _num(dy)
    if not mon or not day:
        return None
    return mon, day, fixed


def split_price(tok_from_price: str):
    """從價錢起點切出 (價錢, 其後黏連的字)。小數取兩位或三位，以其後是否為日期／月計／空判斷。"""
    def valid(rest):
        return rest == "" or DATE_RE.match(rest) or re.fullmatch(SUBT, rest) or (DATE_RE.match(rest) and True)
    m2 = re.match(PRICE2, tok_from_price)
    if m2:
        rest = tok_from_price[m2.end():]
        rest_tok = rest.split()[0] if rest.split() else ""
        if rest == "" or rest[0].isspace() or DATE_RE.match(rest) or (re.match(rf"(?:{SUBT})(?:{DATE})?$", rest_tok) and rest_tok[0] not in "〇○") \
                or (re.fullmatch(rf"[{N}]{{2,}}·[{D}]{{2,4}}", rest_tok) and rest_tok[0] not in "〇○"):
            return m2.group(0), rest
    m3 = re.match(PRICE, tok_from_price)
    if m3:
        return m3.group(0), tok_from_price[m3.end():]
    return None, tok_from_price


def parse_item(line: str):
    """一行書目 → dict(name, price, date, note, subtotal)。"""
    glued = re.search(rf"(?<=[{UNIT}日])({SUBT})$", line)   # 書名末單位或日期直接黏月計（無空格）
    pre_sub = ""
    if glued:
        pre_sub, line = glued.group(1), line[:glued.start()]
    toks = list(re.finditer(r"\S+", line))
    price = None
    has_unit = True
    name_end = None
    rest = ""
    for t in toks:
        if re.match(rf"^(?:见泉|豫约|预约)?(?:〔[{N}]+〕|(?:[{N}](?:{BR})?)+)·(?:[{D}]|〔[{D}]〕)", t.group(0)):
            p, after = split_price(line[t.start():])
            if p and not DATE_RE.search(line[:t.start()]) and not (len(line[:t.start()]) > 60 and re.fullmatch(SUBT, p)):
                price, rest, name_end = p, after, t.start()
                break
    if price is not None:
        name = line[:name_end].strip()
    else:
        # 無價錢（贈、換、索得等）：書名取到第一個帶冊枚單位的詞
        words = [t for t in toks]
        end = 0
        has_unit = False
        for i, t in enumerate(words):
            if re.search(rf"[{UNIT}]$", re.sub("[〔〕]", "", re.sub(BR, "", t.group(0)))) or re.search(rf"[一二三四五六七八九十〇○]+[{UNIT}]", t.group(0)):
                end = i
                has_unit = True
                break
        glue = re.search(DATE, words[end].group(0)) if words else None
        if glue and glue.start() > 0:   # 無空格黏連：「…二本西谛寄赠六月十六日」
            head = words[end].group(0)[:glue.start()]
            counts = list(re.finditer(rf"[一二三四五六七八九十〇○]+[{UNIT}]", head))
            if counts:
                cut = words[end].start() + counts[-1].end()
                line = line[:cut] + " " + line[cut:]
                words = list(re.finditer(r"\S+", line))
                end = next(i for i, t in enumerate(words) if t.end() >= cut)
                has_unit = True
        if not has_unit:
            for i, t in enumerate(words):
                if i and re.search("[赠贻寄诒与]", t.group(0)):
                    end = i - 1
                    break
        name = line[:words[end].end()].strip() if words else line
        rest = line[words[end].end():] if words else ""
        if not rest.strip() and False:
            pass
    rest = rest.strip()
    sub = pre_sub
    if not sub:
        m0 = re.match(rf"({SUBT})(?=(?:{DATE}))", rest) or re.fullmatch(rf"([{N}]{{2,}}·[{D}]{{2,4}})", rest)
        if m0 and rest[0] not in "〇○":      # 月計在日期之前（「二·五〇一五〇·三〇〇十月三十一日」）或兩位小數的月計
            sub, rest = m0.group(1), rest[m0.end():].strip()
    m = None if pre_sub else re.search(rf"(?<=日)((?:见泉|豫约|预约)?[{N}]+·[{D}]{{2,4}})$", rest) or re.search(rf"({SUBT})$", rest)
    if m and (m.start() == 0 or not re.search(rf"[{N}]$", rest[:m.start()]) or True):
        # 價錢黏月計（如「一·四○六八·○○○」）：價錢已在 split_price 取兩位，此處 rest 即月計本身
        sub = m.group(1)
        rest = rest[:m.start()].strip()
    date = ""
    note_pre = note_post = ""
    dm = DATE_RE.search(rest)
    if dm:
        date = dm.group(0)
        note_pre, note_post = rest[:dm.start()].strip(), rest[dm.end():].strip()
        pm = re.fullmatch(rf"((?:[{N}](?:{BR})?)+·[{D}]{{2}})", note_post.split()[-1]) if note_post and not price else None
        if pm:                       # 日期在前、價錢在後（「五月二十日 二四·○○」）
            price = pm.group(1)
            note_post = note_post[:note_post.rfind(pm.group(1))].strip()
    else:
        note_pre = rest
    return {"name": name, "price": price or "", "date": date, "note": " ".join(x for x in (note_pre, note_post) if x),
            "notepre": note_pre, "subtotal": sub, "unit": has_unit}


def parse(raw: str, year: int):
    lines = []
    for l in raw.replace("\r", "").split("\n"):
        l = l.rstrip()
        st = l.strip().strip("\u3000")
        if lines and st and not l.startswith("\u3000"):
            prev = lines[-1].strip()
            # 折行：單獨成行的日期，或前一條尚無價錢的單獨價錢，併回上一行
            if re.fullmatch(DATE, st) or (re.fullmatch(rf"(?:[{N}](?:{BR})?)+·[{D}]{{2,4}}", st) and prev
                    and parse_item(prev)["price"] == "" and not DATE_RE.search(prev) and not re.fullmatch(SUBT, prev)
                    and not FOOT.match(prev) and not prev.endswith("书帐")):
                lines[-1] = lines[-1] + " " + st
                continue
        lines.append(l)
    out = {"year": year, "title": "", "blocks": []}
    review = []
    cur_md = None
    footer = False
    para_mode = False
    addr = False
    prev_md = None
    blocks = out["blocks"]
    for ln in lines:
        s = ln.strip().strip("　").strip()
        if not s or s == "---":
            continue
        if re.fullmatch(r"\d{4}年书帐及附录", s):
            out["title"] = s
            continue
        if s == "鲁迅" and not blocks:
            continue
        if re.match(r"^\[\d+\]", s):
            blocks.append({"t": "fn", "text": s})
            continue
        if s == "居帐":
            blocks.append({"t": "head", "text": s})
            addr = True
            continue
        if addr and s != "书帐":
            blocks.append({"t": "addr", "text": s})
            continue
        addr = False
        if s == "西牖书钞":
            blocks.append({"t": "head", "text": s})
            para_mode = footer = True
            continue
        if para_mode:
            blocks.append({"t": "para", "text": s})
            continue
        if not footer and FOOT.match(s):
            footer = True
        if footer:
            blocks.append({"t": "foot", "text": s})
            continue
        if re.search(r"[书居]帐$", s) and "·" not in s and not re.search(rf"[{N}]{{3}}", s):
            blocks.append({"t": "head", "text": s})
            continue
        if re.fullmatch(SUBT, s):
            blocks.append({"t": "sub", "text": s})
            continue
        if ln.startswith("　") and blocks and blocks[-1]["t"] in ("item", "child"):
            blocks.append({"t": "child", "text": s})
            continue
        it = parse_item(s)
        if not it["price"] and not it["date"] and not it["unit"] and blocks and blocks[-1]["t"] in ("item", "child"):
            blocks.append({"t": "child", "text": s})   # 無價、無日期、無冊枚單位：視為上一條的續行（人名清單等）
            continue
        d = it["date"]
        fixed = False
        if d:
            r = resolve_date(d)
            if r:
                cur_md = f"{r[0]:02d}-{r[1]:02d}"
                if prev_md and cur_md < prev_md:
                    review.append({"year": year, "line": s, "why": f"日期倒序（前一個明寫日期為 {prev_md}），照錄，沿用以行序為準"})
                prev_md = cur_md
                fixed = r[2]
            else:
                review.append({"year": year, "line": s, "why": "日期無法解析"})
        row = {"t": "item", "name": it["name"], "price": it["price"], "date": d, "note": it["note"], "md": cur_md}
        if it["notepre"] and it["notepre"] != it["note"]:
            row["notepre"] = it["notepre"]
        if d and d[0] in "〔〖[［" and not fixed:
            review.append({"year": year, "line": s, "why": "日期為編者括號補記（〔〕〖〗[]），照錄"})
        if fixed:
            row["fixed"] = True
            review.append({"year": year, "line": s, "why": "日期含方括號校注，連結依校注讀法"})
        if not it["price"] and not d and not it["note"] and not it["name"]:
            review.append({"year": year, "line": s, "why": "無法切欄"})
        blocks.append(row)
        if it["subtotal"]:
            blocks.append({"t": "sub", "text": it["subtotal"]})
    return out, review


def convert(out):
    """逐欄簡→繁（只動文字欄）。"""
    out["title"] = to_trad(out["title"])
    for b in out["blocks"]:
        for k in ("text", "name", "note", "notepre"):
            if k in b:
                b[k] = to_trad(b[k])
        if b["t"] == "item":
            for k in ("date", "price"):
                b[k] = to_trad(b[k])
    return out


def row_text(b):
    return "".join(b.get(k, "") for k in ("name", "price", "date", "note"))


def cn_num(n: int) -> str:
    dg = "〇一二三四五六七八九"
    if n <= 10:
        return "十" if n == 10 else dg[n]
    if n < 20:
        return "十" + dg[n - 10]
    return dg[n // 10] + "十" + (dg[n % 10] if n % 10 else "")


def load_all():
    """讀 data/shuzhang/YYYY.json → {年: 資料}（供 build.py 使用）。"""
    out = {}
    for p in sorted(glob.glob(os.path.join(DATA, "[0-9][0-9][0-9][0-9].json"))):
        with open(p, encoding="utf-8") as f:
            d = json.load(f)
        out[d["year"]] = d
    return out


def layout(data):
    """資料 → 版面段落：[{head, kind: table|para, rows, foot}]。
    item 列帶 first（該日期在本年頁的第一列，掛錨點 d-YYYY-MM-DD）、inherit（日期沿用上一條）。"""
    y = data["year"]
    secs, cur, seen = [], None, set()
    fns, fn_sec = [], None

    def new(head=None, kind="table"):
        nonlocal cur
        cur = {"head": head, "kind": kind, "rows": [], "foot": []}
        secs.append(cur)
        return cur

    for b in data["blocks"]:
        t = b["t"]
        if t == "head":
            new(b["text"], "para" if b["text"] in ("西牖書鈔", "西牖书钞") else "addr" if b["text"] in ("居帳", "居帐") else "table")
            continue
        if cur is None:
            new()
        if t == "item":
            iso = f"{y}-{b['md']}" if b.get("md") else None
            row = dict(b, fixed=b.get("fixed", False), iso=iso, inherit=not b["date"], first=bool(iso and iso not in seen))
            if iso:
                seen.add(iso)
            if b.get("md"):
                mo, dy = b["md"].split("-")
                row["md_text"] = f"{cn_num(int(mo))}月{cn_num(int(dy))}日"
            cur["rows"].append(row)
        elif t == "addr":
            if cur["kind"] != "addr":
                cur["kind"] = "addr"
            cur["rows"].append(b)
        elif t == "fn":
            if not fns:
                fns.append(b)
                fn_sec = {"head": "居帳腳註", "kind": "fn", "rows": [], "foot": []}
            fn_sec["rows"].append(b)
        elif t in ("sub", "child"):
            cur["rows"].append(b)
        elif t == "foot":
            cur["foot"].append(b["text"])
        elif t == "para":
            cur["rows"].append(b)
    if fn_sec:
        secs.append(fn_sec)
    return secs


def main(argv):
    only = {int(a) for a in argv if a.isdigit()}
    allrev = []
    for p in sorted(glob.glob(os.path.join(DATA, "raw", "*.txt"))):
        y = int(os.path.basename(p)[:4])
        if only and y not in only:
            continue
        with open(p, encoding="utf-8") as f:
            out, rev = parse(f.read(), y)
        out = convert(out)
        with open(os.path.join(DATA, f"{y}.json"), "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=0)
            f.write("\n")
        allrev += rev
        n = sum(1 for b in out["blocks"] if b["t"] == "item")
        print(f"{y}: {n} 條，疑點 {len(rev)}")
    rp = os.path.join(ROOT, "data", "review", "shuzhang.json")
    old = {}
    if only and os.path.exists(rp):
        with open(rp, encoding="utf-8") as f:
            old = json.load(f)
        allrev = [r for r in old.get("items", []) if r["year"] not in only] + allrev
    with open(rp, "w", encoding="utf-8") as f:
        json.dump({"_說明": "書帳整理時發現的疑點（原文照錄不改）：日期含校注、解析不了的行等。", "items": allrev}, f, ensure_ascii=False, indent=1)
        f.write("\n")


if __name__ == "__main__":
    main(sys.argv[1:])
