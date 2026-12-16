"""建置靜態網站：讀 data/，以 templates/ 產生 HTML 到 repo 根目錄。

用法：python3 scripts/build.py          建置並驗證
      python3 scripts/build.py --check  只驗證不寫檔
驗證失敗時以非零狀態結束。
"""
from __future__ import annotations

import argparse
import glob
import html
import hashlib
import json
import os
import re
import sys
from collections import defaultdict

from jinja2 import Environment, FileSystemLoader, StrictUndefined

sys.path.insert(0, os.path.dirname(__file__))
import lxcal  # noqa: E402
import diary_links  # noqa: E402
import luxunlib  # noqa: E402
import letter_links  # noqa: E402
import shuxin_links  # noqa: E402
import diary_letters  # noqa: E402
import scriptconv  # noqa: E402
import peoplelib  # noqa: E402
import shuzhang  # noqa: E402
from markupsafe import Markup  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
SITE_TITLE = "寒星闇故園"
GA_ID = "G-LVJJ4GY9FC"

KIND_ORDER = ["小說", "散文", "散文詩", "雜文", "詩", "學術", "輯校", "序跋", "書信", "譯作"]
BASIS_MARK = {"written": "寫", "published": "刊", "heading": "集", "edited": "編", "estimated": "估"}
BASIS_NAME = {"written": "寫作", "published": "發表", "heading": "集內年份", "edited": "編定／出版", "estimated": "估定"}

# 底本字形：依來源名稱推定；個別作品可在 works.json 的 source.script 寫 orig／s2t／ws 覆寫。
SCRIPT_LABEL = {
    "orig": "一九三八年版繁體原貌（據掃描頁錄入）",
    "s2t": "簡體來源（一九八一年版系統）經 OpenCC s2t 轉為繁體並校核",
    "ws": "維基文庫繁體錄入稿（其中簡體頁已以 OpenCC s2t 轉為繁體）",
}
SCRIPT_BY_SOURCE = (("維基文庫（Commons 掃描）", "orig"), ("虛閣網", "s2t"), ("中文馬克思主義文庫", "s2t"), ("維基文庫", "ws"))


def script_label(source):
    """作品 source 欄位 → 底本字形說明（無從判斷時回空字串）。"""
    if not source:
        return ""
    code = source.get("script")
    if code is None:
        code = next((c for pre, c in SCRIPT_BY_SOURCE if source.get("name", "").startswith(pre)), None)
    return SCRIPT_LABEL.get(code, code or "")


errors: list[str] = []
warnings: list[str] = []


def err(msg):
    errors.append(msg)


def load(name, default):
    p = os.path.join(DATA, name)
    if not os.path.exists(p):
        return default
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def load_text(work):
    """作品正文 HTML 片段：data/texts/<collection>/<id>.html"""
    p = os.path.join(DATA, "texts", work["collection"], work["id"] + ".html")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return f.read()
    return None


VERSE_MAXLEN = 24  # 非詩類作品中，段內各行皆不超過此字數且至少兩行者視為韻文


def _plain(h):
    return re.sub(r"<[^>]+>", "", h)


def _verse_lines(body):
    """把段落內容依 <br> 拆行，去除行首全形空格／行尾空白，丟棄空行。"""
    lines = re.split(r"<br\s*/?>", body)
    out = []
    for l in lines:
        l = re.sub(r"^[\s\u3000]+|[\s\u3000]+$", "", l)
        if _plain(l).strip():
            out.append(l)
    return out


def format_verse(html, is_poem):
    """韻文排版：詩類作品整篇處理，其他作品只處理「多行短句」段落。
    輸出 <p class="verse">，各行以 <br> 逐行換行；樣式見 style.css 的 .verse。"""
    if is_poem:
        # <dl><dd>…</dd></dl> 舊式縮排寫法（含巢狀錯誤）→ 一節一段
        if "<dl" in html:
            html = re.sub(r"</?dl>", "\x01", html)
            html = re.sub(r"<dd>", "", html)
            html = html.replace("</dd>", "<br>")
            parts = [p for p in html.split("\x01") if _plain(p).strip()]
            html = "\n".join(p if "<p" in p else "<p>" + p + "</p>" for p in parts)

    def para(m):
        attrs, body = m.group(1), m.group(2)
        if "class=" in attrs:
            return m.group(0)
        lines = _verse_lines(body)
        if not lines:
            return ""
        longest = max(len(_plain(l)) for l in lines)
        if is_poem:
            verse = longest <= 40 or len(lines) > 1
        else:
            verse = len(lines) >= 2 and longest <= VERSE_MAXLEN
        if not verse:
            return m.group(0)
        return '<p class="verse">' + "<br>\n".join(lines) + "\n</p>"

    html = re.sub(r"<p([^>]*)>(.*?)</p>", para, html, flags=re.S)
    if is_poem:
        html = re.sub(r"\n\s*<br>\s*(?=\n|$)", "\n", html)  # 段落之間游離的 <br>
        html = re.sub(r"(?m)^[\s\u3000]+$", "", html)
    return html


def date_sort_key(d):
    """日期字串（YYYY、YYYY-MM、YYYY-MM-DD）排序鍵；月份不明者排最後。"""
    if not d:
        return "9999"
    parts = d.split("-")
    return "-".join(parts + ["99"] * (3 - len(parts)))


def fmt_date(d):
    if not d:
        return ""
    p = [int(x) for x in d.split("-")]
    if len(p) == 1:
        return f"{p[0]}年"
    if len(p) == 2:
        return f"{p[0]}年{p[1]}月"
    return f"{p[0]}年{p[1]}月{p[2]}日"


def fmt_md(d):
    """年譜作品清單用：只顯示月日。"""
    if not d:
        return "月日不詳"
    p = [int(x) for x in d.split("-")]
    if len(p) == 1:
        return "月日不詳"
    if len(p) == 2:
        return f"{p[1]}月"
    return f"{p[1]}月{p[2]}日"


class Site:
    def __init__(self, check_only=False):
        self.check_only = check_only
        self.env = Environment(loader=FileSystemLoader(os.path.join(ROOT, "templates")),
                               undefined=StrictUndefined, autoescape=True,
                               trim_blocks=True, lstrip_blocks=True)
        self.env.filters["date"] = fmt_date
        self.env.filters["md"] = fmt_md
        self.env.globals.update(MAINJS_V=hashlib.md5(open(os.path.join(ROOT, "js", "main.js"), "rb").read()).hexdigest()[:8],
            SEARCHJS_V=hashlib.md5(open(os.path.join(ROOT, "js", "search.js"), "rb").read()).hexdigest()[:8], SITE_TITLE=SITE_TITLE, GA_ID=GA_ID, BASIS_MARK=BASIS_MARK,
                                BASIS_NAME=BASIS_NAME, script_label=script_label, SCRIPT_LABEL=SCRIPT_LABEL, FIRST=lxcal.FIRST_YEAR, LAST=lxcal.LAST_YEAR)
        self.written: list[str] = []
        self.chars: set[str] = set()

    def render(self, tpl, out, **ctx):
        """渲染繁體頁，並同時產生 s/ 之下的簡體頁（OpenCC t2s，建置時預先轉好）。"""
        depth = out.count("/")
        ctx.setdefault("root", "../" * depth)
        ctx.setdefault("path", out)
        tpl_obj = self.env.get_template(tpl)
        trad = tpl_obj.render(simp=False, other=ctx["root"] + "s/" + out, **ctx)
        simp = scriptconv.to_simplified_page(
            tpl_obj.render(simp=True, other="../" + ctx["root"] + out, **ctx))
        self.chars |= scriptconv.text_chars(trad)
        self.written += [out, "s/" + out]
        if self.check_only:
            return
        for rel, text in ((out, trad), ("s/" + out, simp)):
            p = os.path.join(ROOT, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)

    def redirect(self, old, new):
        """舊網址跳轉頁：meta refresh + canonical，不進搜尋索引；繁簡各一頁（相對路徑同構，簡體頁自然指向簡體新址）。"""
        rel = os.path.relpath(new, os.path.dirname(old)).replace(os.sep, "/")
        if not os.path.exists(os.path.join(ROOT, new)) and not self.check_only:
            err(f"跳轉目標不存在：{old} → {new}")
        title = html.escape(SITE_TITLE)
        page = ('<!doctype html>\n<html lang="zh-Hant"><head><meta charset="utf-8">'
                f'<title>已移動｜{title}</title><meta name="robots" content="noindex">'
                f'<link rel="canonical" href="{rel}"><meta http-equiv="refresh" content="0; url={rel}"></head>'
                f'<body data-pagefind-ignore><p>本頁已移至 <a href="{rel}">新址</a>。</p>'
                f'<script>location.replace("{rel}"+location.hash)</script></body></html>\n')
        self.written += [old, "s/" + old]
        if self.check_only:
            return
        for rp in (old, "s/" + old):
            p = os.path.join(ROOT, rp)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(page)

    def write_fold(self):
        """js/fold.js：搜尋頁用的簡繁字表（由本次建置的全部文字產生）。"""
        if self.check_only:
            return
        t2s, r = scriptconv.fold_table(self.chars)
        dump = lambda d: json.dumps(d, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        with open(os.path.join(ROOT, "js", "fold.js"), "w", encoding="utf-8") as f:
            f.write("// 自動產生（scripts/build.py），勿手改。T2S：繁→簡單字；R：簡→本站出現過的繁體字（含自身）\n"
                    f"window.LX_FOLD={{T2S:{dump(t2s)},R:{dump(r)}}};\n")


def _strip(h):
    return re.sub(r"<[^>]+>", "", h or "")


def people_nianpu(years, names):
    """年譜提及處：許譜正文（附句）與蔡譜補註（只連不引）。錨點 n-N 依補註排序後的序號。"""
    hits = []
    for e in years:
        y = e["year"]
        xu = _strip(e.get("xu", ""))
        for sent in re.split(r"(?<=[。；])", xu):
            if any(n in sent for n in names):
                hits.append({"year": y, "src": "許譜", "anchor": "", "snippet": sent.strip()[:80]})
                break
        notes = sorted(e.get("notes", []), key=lambda n: n.get("sort", "9999"))
        for i, n in enumerate(notes, 1):
            if any(x in n.get("text", "") for x in names):
                hits.append({"year": y, "src": n.get("src", "補註"), "anchor": f"#n-{i}", "snippet": ""})
    return hits


def year_meta(y):
    r = lxcal.reign(y)
    return {"year": y, "ganzhi": lxcal.ganzhi(y), "age": lxcal.age(y), "ageLabel": lxcal.age_label(y),
            "reignLabel": r["label"], "dynasty": r["dynasty"], "reign": r["reign"], "reignYear": r["reignYear"]}


def validate_years(years):
    ys = [e["year"] for e in years]
    if ys != list(range(lxcal.FIRST_YEAR, lxcal.LAST_YEAR + 1)):
        err("years.json 年份不完整或順序錯誤")
    for e in years:
        m = year_meta(e["year"])
        for k in ("ganzhi", "age", "dynasty", "reign", "reignYear"):
            if e.get(k) != m[k]:
                err(f"years.json {e['year']} 欄位 {k}={e.get(k)!r} 與計算值 {m[k]!r} 不符")


def validate_works(works, collections):
    seen = set()
    coll_ids = {c["id"] for c in collections}
    for w in works:
        wid = w.get("id")
        if not wid or not re.fullmatch(r"[a-z0-9][a-z0-9-]*", wid):
            err(f"作品 id 不合法：{wid!r}（{w.get('title')}）")
        if wid in seen:
            err(f"作品 id 重複：{wid}")
        seen.add(wid)
        y = w.get("year")
        if not isinstance(y, int) or not lxcal.FIRST_YEAR <= y <= lxcal.LAST_YEAR:
            err(f"作品 {wid}《{w.get('title')}》繫年無效：{y!r}")
        if w.get("yearBasis") not in BASIS_MARK:
            err(f"作品 {wid} 繫年依據無效：{w.get('yearBasis')!r}")
        if w.get("kind") not in KIND_ORDER:
            err(f"作品 {wid} 類別無效：{w.get('kind')!r}")
        if w.get("collection") not in coll_ids:
            err(f"作品 {wid} 所屬集不存在：{w.get('collection')!r}")


LUXUNLIB_DIARY = "https://luxunlib.com/diary/"
# 日記缺漏：正在解析掃描中，將陸續補入。1922 年為原稿已佚，維持許壽裳摘錄斷片說明。
LUXUNLIB_START = {}  # 各年 1 月 1 日單則頁
SCANNING = {}



def annotate_letters(text, w, pairs):
    """《兩地書》各信標題加錨點，並在已配對的信下方附『當日日記』連結（雙向連結的書信端）。"""
    if not text or w["collection"] != "liangdishu":
        return text
    by_label = {p["anchor"]: p for p in pairs if p["work"] == w["id"]}

    def sub(m):
        no = m.group(1)
        anchor = "ldz-" + re.sub(r"<[^>]+>", "", no).strip()
        p = by_label.get(anchor)
        h = f'<h2 id="{anchor}">{no}</h2>'
        if p:
            links = "、".join(f'<a class="diary-link" href="../../diary/{d[:4]}/{d[5:]}.html">{d} 日記</a>' for d in p["diary"])
            h += f'<p class="letter-diary">日記：{links}</p>'
        return h
    return re.sub(r"<h2>(.*?)</h2>", sub, text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    site = Site(check_only=args.check)
    bills = shuzhang.load_all()          # data/shuzhang/YYYY.json
    site.env.globals["BILL_YEARS"] = set(bills)
    letter_pairs = [dict(e, diary=[d['date'] for d in e['diary']], dsent=e['diary']) for e in letter_links.load_links()]
    # 《書信》集：信 ⇄ 日記配對
    shuxin_pairs = [dict(e, diary=sorted({d['date'] for d in e['diary']}), dsent=e['diary']) for e in shuxin_links.load_links()]
    shuxin_by_work = {p["work"]: p for p in shuxin_pairs}

    years = load("years.json", [])
    collections = load("collections.json", [])
    works = load("works.json", [])
    translations = load("translations.json", [])
    appendix = load("appendix.json", [])
    diary_years = sorted(int(os.path.basename(p)[:4]) for p in glob.glob(os.path.join(DATA, "diary", "*.json")))
    diary = {y: load(f"diary/{y}.json", {"days": [], "meta": {}}) for y in diary_years}
    diary_dates = {d["date"] for y in diary_years for d in diary[y]["days"]}

    validate_years(years)
    validate_works(works, collections)

    # 人物：別名表、日記人名統計、立頁名單
    people_all = peoplelib.load_people()
    pdays = [(d["date"], d["text"]) for y in diary_years for d in diary[y]["days"]]
    pres = peoplelib.scan(people_all, pdays)
    bios = load("people/bios.json", {})
    ppages = [p for p in peoplelib.selected(people_all, pres) if p["cat"] == "kin" or p["id"] in bios]
    pmatcher = peoplelib.Matcher(people_all)
    plinkable = {p["id"] for p in ppages if not (p.get("note") or "").startswith("待查")}

    coll_by_id = {c["id"]: c for c in collections}
    works_by_year = defaultdict(list)
    works_by_coll = defaultdict(list)
    for w in works:
        w["sortDate"] = date_sort_key((w.get(w.get("yearBasis")) or {}).get("date")
                                      if w.get("yearBasis") in ("written", "published") else None)
        w["listDate"] = (w.get(w["yearBasis"]) or {}).get("date") if w.get("yearBasis") in ("written", "published") else None
        w["coll"] = coll_by_id.get(w["collection"], {"id": w["collection"], "title": w["collection"]})
        w["url"] = f"works/{w['collection']}/{w['id']}.html"
        w["hasText"] = load_text(w) is not None if not args.check else True
        works_by_year[w.get("year")].append(w)
        works_by_coll[w["collection"]].append(w)
    for t in translations:
        works_by_year[t.get("year")].append({**t, "kind": "譯作", "sortDate": date_sort_key(t.get("date")),
                                             "listDate": t.get("date"), "isTranslation": True})

    published_by_year = defaultdict(list)
    for c in collections:
        py = (c.get("published") or {}).get("year")
        if py:
            published_by_year[py].append(c)
    for t in translations:
        py = (t.get("published") or {}).get("year")
        if py:
            published_by_year[py].append({**t, "isTranslation": True})

    # 年譜頁
    all_years = [year_meta(y) for y in range(lxcal.FIRST_YEAR, lxcal.LAST_YEAR + 1)]
    years_by_y = {e["year"]: e for e in years}
    anchors_by_year = {}
    for i, ym in enumerate(all_years):
        y = ym["year"]
        e = years_by_y.get(y, {})
        anchors_by_year[y] = set()
        notes = sorted(e.get("notes", []), key=lambda n: n.get("sort", "9999"))
        site.render("year.html", f"nianpu/{y}.html", y=ym, e=e, notes=notes,
                    published=published_by_year.get(y, []),
                    prev=all_years[i - 1] if i else None,
                    next=all_years[i + 1] if i + 1 < len(all_years) else None,
                    all_years=all_years, diary=y in diary_years, diary_n=len(diary[y]["days"]) if y in diary_years else 0)
    counts = {y: len(v) for y, v in works_by_year.items()}
    site.render("nianpu_index.html", "nianpu/index.html", all_years=all_years, counts=counts,
                years=years_by_y)

    # 全集
    for c in collections:
        items = sorted(works_by_coll.get(c["id"], []), key=lambda w: w.get("order", 0))
        site.render("collection.html", f"works/{c['id']}/index.html", c=c, items=items)
        for j, w in enumerate(items):
            text = load_text(w)
            if text is None:
                continue
            text = format_verse(text, w.get("kind") == "詩")
            text = annotate_letters(text, w, letter_pairs)
            site.render("work.html", w["url"], w=w, c=c, text=text, sx=shuxin_by_work.get(w["id"]),
                        prev=items[j - 1] if j else None,
                        next=items[j + 1] if j + 1 < len(items) else None,
                        diary_years=diary_years, diary_dates=diary_dates,
                        diary_months={d[:7] for d in diary_dates})
    vols = defaultdict(list)
    for c in collections:
        vols[c.get("vol1938") or 0].append(c)
    site.render("works_index.html", "works/index.html", vols=dict(sorted(vols.items())),
                counts={k: len(v) for k, v in works_by_coll.items()})

    import opencc
    _t2s = opencc.OpenCC("t2s")
    def _k(s):
        return re.sub(r"[\s《》〈〉（）()]", "", _t2s.convert(s))
    yw = [w for w in works if w["collection"] == "buyi-yiwen"]
    for t in translations:
        key = _k(re.sub(r"[（(].*?[）)]|\s*第[一二]部", "", t["title"]))
        ps = [{"title": w["title"], "url": w["id"].rsplit("-", 1)[0] + "/" + w["id"] + ".html"} for w in yw
              if key and key in _k(w["title"]) and w["hasText"]]
        if ps:
            t["prefaces"] = [{"title": p["title"], "url": "../works/" + p["url"]} for p in ps]
    site.render("translations.html", "works/translations.html", translations=sorted(translations, key=lambda t: (t.get("vol1938") or 0, t["id"])))
    works_by_date = defaultdict(list)    # 當日寫成（或首次發表）的作品，不含《書信》集
    letters_by_date = defaultdict(list)  # 《書信》集中繫於當日者
    for w in works:
        dts = set()
        wd = (w.get("written") or {}).get("date")
        if wd and len(wd) == 10:
            dts.add(wd)
        pd = (w.get("published") or {}).get("date")
        if w.get("yearBasis") == "published" and pd and len(pd) == 10:
            dts.add(pd)
        for dt in dts:
            (letters_by_date if w["collection"] == "shuxin" else works_by_date)[dt].append(w)
    link_map = diary_links.load_link_map()
    # 書帳：有日記頁的日期才連結，日記當日頁反向連回
    day_pages = set()
    for y in diary_years:
        if diary[y]["days"]:
            day_pages |= {d["date"] for d in diary[y]["days"]}
            day_pages |= {dt for dt in set(works_by_date) | set(letters_by_date) if dt[:4] == str(y)}
    bills_n = defaultdict(int)
    for y, bd in bills.items():
        for b in bd["blocks"]:
            if b["t"] == "item" and b.get("md"):
                bills_n[f"{y}-{b['md']}"] += 1
    serial_left = []
    MARKRE = diary_letters.MARK
    WEEK = "一二三四五六日"
    import datetime as _dtm
    for y in diary_years:
        # 日記條目，加上「當日有繫年作品、但本站日記無該日條目」的日期（補成無日記條目的日頁）
        have = {d["date"] for d in diary[y]["days"]}
        if diary[y]["days"]:
            for dt in sorted(set(works_by_date) | set(letters_by_date)):
                if dt[:4] == str(y) and dt not in have:
                    diary[y]["days"].append({"date": dt, "weather": "", "text": "", "nodiary": True})
        diary[y]["days"].sort(key=lambda d: d["date"])
        months = defaultdict(list)
        for d in diary[y]["days"]:
            txt = d.get("raw") or d["text"]   # raw＝日記原文（含括號序號）；序號只在連結成功後於渲染時去掉
            lks = [{"sentence": x["sentence"], "url": f"works/liangdishu/{p['work']}.html#{p['anchor']}", "sender_is_lu": p["sender"] == "魯迅", "names": ["廣平", "景宋"]}
                   for p in letter_pairs for x in p.get("dsent", []) if x["date"] == d["date"]]
            lks += [{"sentence": x["sentence"], "url": f"works/shuxin/{p['work']}.html", "sender_is_lu": True, "names": shuxin_links.aliases(p["recipient"])}
                    for p in shuxin_pairs for x in p.get("dsent", []) if x["date"] == d["date"]]
            marked, _done = diary_letters.inline(txt, lks)
            marked, gone = diary_letters.strip_serials(marked)   # 未連到本站書信者，編號亦去掉
            if gone:
                serial_left.append({"date": d["date"], "removed": gone, "text": txt[:120] if len(txt) <= 120 else txt})
            def _render(pre):
                h = diary_links.linkify(marked, d["date"], link_map, prefix=pre)
                h = peoplelib.link_names(str(h), d["date"], pmatcher, plinkable, prefix=pre + "people/")
                return Markup(diary_letters.render_marks(h, pre))
            d["html"] = _render("../../")      # 每日頁（diary/YYYY/MM-DD.html）
            d["html_year"] = _render("../")    # 年頁月份區塊（diary/YYYY.html）
            flat = re.sub(r"\s+", "", MARKRE.sub(lambda m: m.group(2), marked))
            d["snippet"] = flat[:26] + "…" if len(flat) > 26 else flat
            d["works"] = list(works_by_date.get(d["date"], []))
            d["letters"] = [{"label": "書信" + w["title"], "url": w["url"]} for w in letters_by_date.get(d["date"], [])]
            seen = {l["url"] for l in d["letters"]}
            for p in letter_pairs:
                if d["date"] in p["diary"]:
                    d["letters"].append({"label": "兩地書" + p["label"], "url": f"works/liangdishu/{p['work']}.html#{p['anchor']}"})
            for p in shuxin_pairs:
                u = f"works/shuxin/{p['work']}.html"
                if d["date"] in p["diary"] and u not in seen:
                    d["letters"].append({"label": "書信" + p["title"], "url": u})
                    seen.add(u)
            d["bills"] = bills_n.get(d["date"], 0)
            d["day"] = int(d["date"][8:])
            d["md"] = d["date"][5:]
            d["wd"] = WEEK[_dtm.date.fromisoformat(d["date"]).weekday()]
            months[int(d["date"][5:7])].append(d)
        yi = year_meta(y)
        alld = diary[y]["days"]
        for i, d in enumerate(alld):
            site.render("diary_day.html", f"diary/{y}/{d['md']}.html", y=y, ym=yi, d=d, month=int(d["date"][5:7]),
                        prev=alld[i - 1] if i else None, next=alld[i + 1] if i + 1 < len(alld) else None)
        mlist = sorted(months)
        real_n = {m: sum(1 for d in months[m] if not d.get("nodiary")) for m in months}
        ext_all = {**luxunlib.by_year(), 1913: luxunlib.year_1913(), 1916: luxunlib.y1916_gap(), 1922: luxunlib.y1922()}.get(y) or {}
        for m in mlist:
            site.render("diary_month.html", f"diary/{y}/{m:02d}.html", y=y, ym=yi, m=m, days=months[m], nreal=real_n[m],
                        prev_m=(f"{mlist[mlist.index(m) - 1]:02d}.html" if mlist.index(m) else None),
                        next_m=(f"{mlist[mlist.index(m) + 1]:02d}.html" if mlist.index(m) + 1 < len(mlist) else None),
                        ext=ext_all.get(m), scanning=SCANNING.get(y), lib_url=LUXUNLIB_DIARY)
        site.render("diary_year.html", f"diary/{y}.html", y=y, ym=yi, months=dict(sorted(months.items())), real_n=real_n,
                    meta=diary[y].get("meta", {}), nd=len(have), scanning=SCANNING.get(y), lib_url=LUXUNLIB_DIARY,
                    ext_months={**luxunlib.by_year(), 1913: luxunlib.year_1913(), 1916: luxunlib.y1916_gap(), 1922: luxunlib.y1922()}.get(y), lib_start=(f"https://luxunlib.com/documents/{LUXUNLIB_START[y]}/" if y in LUXUNLIB_START else None),
                    prev=y - 1 if y - 1 in diary_years else None, next=y + 1 if y + 1 in diary_years else None)
    if not args.check:
        with open(os.path.join(DATA, "review", "diary-serials.json"), "w", encoding="utf-8") as f:
            json.dump({"_說明": "日記中未能連到本站書信、而於渲染時去掉的信件括號編號（原文 data/diary 不變）；removed 為被去掉的括號，text 為該日原文。",
                       "count": sum(len(x["removed"]) for x in serial_left), "days": serial_left}, f, ensure_ascii=False, indent=1)
    site.render("diary_index.html", "diary/index.html", diary_years=diary_years,
                dmonths={y: {m: sum(1 for d in diary[y]["days"] if int(d["date"][5:7]) == m and not d.get("nodiary")) for m in range(1, 13)} for y in diary_years},
                dcounts={y: sum(1 for d in diary[y]["days"] if not d.get("nodiary")) for y in diary_years}, dmeta={y: diary[y].get("meta", {}) for y in diary_years},
                scanning=SCANNING, lib_url=LUXUNLIB_DIARY)

    # 書帳：總目與逐年頁
    by_y = sorted(bills)
    idx = []
    for i, y in enumerate(by_y):
        bd = bills[y]
        secs = shuzhang.layout(bd)
        n_items = sum(1 for b in bd["blocks"] if b["t"] == "item")
        yi = year_meta(y)
        site.render("shuzhang_year.html", f"shuzhang/{y}.html", y=y, ym=yi, secs=secs, n_items=n_items,
                    daypages={d for d in day_pages if d[:4] == str(y)}, has_diary=y in diary_years,
                    prev=by_y[i - 1] if i else None, next=by_y[i + 1] if i + 1 < len(by_y) else None)
        for b in bd["blocks"]:
            if b["t"] == "item" and b.get("md") and f"{y}-{b['md']}" not in day_pages:
                warnings.append(f"書帳 {y} {b['md']} 無日記頁，日期維持純文字")
                break
        idx.append({"year": y, "ganzhi": yi["ganzhi"], "n": n_items,
                    "total": " ".join(b["text"] for b in bd["blocks"] if b["t"] == "foot")})
    if idx:
        site.render("shuzhang_index.html", "shuzhang/index.html", years=idx)

    # 人物頁與索引
    def _pk(p):
        return (0, 0) if p["cat"] == "kin" else (1, -pres[p["id"]]["n"])
    letters_by = defaultdict(list)
    for w in works:
        if w["collection"] == "shuxin" and w.get("recipient"):
            for nm in re.split(r"[、，,]", w["recipient"]):
                letters_by[nm.strip()].append(w)
    KIN_ORDER = ["周伯宜", "魯瑞", "朱安", "周作人", "羽太信子", "周建人", "羽太芳子", "王蘊如", "許廣平", "周海嬰"]
    rows = []
    for p in ppages:
        r = pres[p["id"]]
        names = [p["name"]] + [a for a in p.get("ynames", []) if a != p["name"]]
        lts = sorted({w["id"]: w for n in names for w in letters_by.get(n, [])}.values(), key=lambda w: (w.get("written") or {}).get("date") or str(w["year"]))
        lts = [{"title": w["title"], "date": (w.get("written") or {}).get("date"), "year": w["year"], "url": w["url"]} for w in lts]
        daysby = defaultdict(list)
        for d in r["days"]:
            daysby[d[:4]].append(d)
        maxn = max(r["byyear"].values(), default=1)
        site.render("person.html", f"people/{p['id']}.html", p=p, st=r, letters=lts, bio=bios.get(p["id"]),
                    liangdishu=p["name"] == "許廣平",
                    aliases=[a for a, _ in r["alias"].most_common() if a != p["name"]],
                    byyear=[(y, r["byyear"].get(y, 0)) for y in diary_years], maxn=maxn,
                    daysby=sorted(daysby.items()), nianpu=people_nianpu(years, names))
        rows.append({"id": p["id"], "name": p["name"], "cat": p["cat"], "rel": p.get("rel"), "life": p.get("life"),
                     "n": r["n"], "nd": len(r["days"]), "first": r["days"][0] if r["days"] else None,
                     "last": r["days"][-1] if r["days"] else None})
    kin_rows = sorted([x for x in rows if x["cat"] == "kin"], key=lambda x: KIN_ORDER.index(x["name"]) if x["name"] in KIN_ORDER else 99)
    fr_rows = sorted([x for x in rows if x["cat"] == "fr"], key=lambda x: -x["n"])
    site.render("people_index.html", "people/index.html", kin=kin_rows, friends=fr_rows, threshold=peoplelib.THRESHOLD)

    # 舊網址跳轉：data/redirects.json（改集別、移除篇目後留下舊址；繁簡各一頁）
    for r in load("redirects.json", []):
        site.redirect(r["from"], r["to"])

    # 首頁、關於
    site.render("index.html", "index.html", all_years=all_years, counts=counts,
                nworks=len(works), ncoll=len(collections), ndiary=len(diary_years))
    site.render("fanli.html", "fanli.html")
    site.render("xiaozhuan.html", "xiaozhuan/index.html", xz=load("xiaozhuan.json", None))
    site.redirect("about.html", "fanli.html")  # 舊「說明」頁網址
    site.render("search.html", "search.html")
    site.write_fold()

    # 交叉驗證：作品頁連回年譜頁；作品皆可由所屬集的目錄頁到達；當日作品／書信出現在日頁
    if not args.check:
        cidx = {}
        for w in works:
            if not w["hasText"]:
                warnings.append(f"作品 {w['id']}《{w['title']}》無正文")
                continue
            with open(os.path.join(ROOT, w["url"]), encoding="utf-8") as f:
                if f"nianpu/{w['year']}.html" not in f.read():
                    err(f"作品頁 {w['url']} 未連回 {w['year']} 年譜")
            cp = f"works/{w['collection']}/index.html"
            if cp not in cidx:
                with open(os.path.join(ROOT, cp), encoding="utf-8") as f:
                    cidx[cp] = f.read()
            if f'href="{w["id"]}.html"' not in cidx[cp]:
                err(f"集目錄 {cp} 未連到作品 {w['id']}")
        for dt, ws in list(works_by_date.items()) + list(letters_by_date.items()):
            fp = os.path.join(ROOT, f"diary/{dt[:4]}/{dt[5:]}.html")
            if not os.path.exists(fp):
                continue
            with open(fp, encoding="utf-8") as f:
                dh = f.read()
            for w in ws:
                if f'href="../../{w["url"]}"' not in dh:
                    err(f"日頁 {dt} 未連到作品 {w['id']}")

    # 書信⇄日記雙向連結驗證
    if not args.check:
        for p in letter_pairs:
            with open(os.path.join(ROOT, f"works/liangdishu/{p['work']}.html"), encoding="utf-8") as f:
                wh = f.read()
            if f'id="{p["anchor"]}"' not in wh:
                err(f"書信 {p['id']} 頁面缺少錨點 {p['anchor']}")
            for dd in p["diary"]:
                if f'href="../../diary/{dd[:4]}/{dd[5:]}.html"' not in wh:
                    err(f"書信 {p['id']} 未連到日記 {dd}")
                with open(os.path.join(ROOT, f"diary/{dd[:4]}/{dd[5:]}.html"), encoding="utf-8") as f:
                    dh = f.read()
                if f'href="../../works/liangdishu/{p["work"]}.html#{p["anchor"]}"' not in dh:
                    err(f"日記 {dd} 未連回書信 {p['id']}")

    # 《書信》集 ⇄ 日記雙向連結驗證
    if not args.check:
        for p in shuxin_pairs:
            with open(os.path.join(ROOT, f"works/shuxin/{p['work']}.html"), encoding="utf-8") as f:
                wh = f.read()
            for dd in p["diary"]:
                if f'href="../../diary/{dd[:4]}/{dd[5:]}.html"' not in wh:
                    err(f"書信 {p['id']} 未連到日記 {dd}")
                with open(os.path.join(ROOT, f"diary/{dd[:4]}/{dd[5:]}.html"), encoding="utf-8") as f:
                    dh = f.read()
                if f'href="../../works/shuxin/{p["work"]}.html"' not in dh:
                    err(f"日記 {dd} 未連回書信 {p['id']}")

    # 日記篇名連結：目標頁面與錨點必須存在
    if not args.check:
        for (ld, lt), lurl in link_map.items():
            fp, _, frag = lurl.partition("#")
            if not os.path.exists(os.path.join(ROOT, fp)):
                err(f"日記 {ld}《{lt}》連結目標不存在：{lurl}")
            elif frag:
                with open(os.path.join(ROOT, fp), encoding="utf-8") as f:
                    if f'id="{frag}"' not in f.read():
                        err(f"日記 {ld}《{lt}》連結錨點不存在：{lurl}")

    # 書帳 ⇄ 日記雙向連結驗證；列出無日記頁（維持純文字）的書帳日期
    if not args.check:
        nolink = defaultdict(list)
        for iso, n in sorted(bills_n.items()):
            y = int(iso[:4])
            if iso not in day_pages:
                nolink[y].append(iso[5:])
                continue
            with open(os.path.join(ROOT, f"diary/{iso[:4]}/{iso[5:]}.html"), encoding="utf-8") as f:
                if f'href="../../shuzhang/{y}.html#d-{iso}"' not in f.read():
                    err(f"日記 {iso} 未連回書帳")
            with open(os.path.join(ROOT, f"shuzhang/{y}.html"), encoding="utf-8") as f:
                sh = f.read()
            if f'id="d-{iso}"' not in sh or f'href="../diary/{iso[:4]}/{iso[5:]}.html"' not in sh:
                err(f"書帳 {y} 缺 {iso} 的錨點或日記連結")
        rp = os.path.join(DATA, "review", "shuzhang.json")
        if os.path.exists(rp):
            with open(rp, encoding="utf-8") as f:
                rv = json.load(f)
            rv["無日記頁之日期"] = {str(y): v for y, v in sorted(nolink.items())}
            with open(rp, "w", encoding="utf-8") as f:
                json.dump(rv, f, ensure_ascii=False, indent=1)
                f.write("\n")

    # 孤兒頁：目錄中有、但本次建置沒產生的 HTML（資料改動後遺留的舊頁）
    if not args.check:
        made = set(site.written)
        for sub in ("works", "nianpu", "diary", "shuzhang", "s"):
            for dp, _, fs in os.walk(os.path.join(ROOT, sub)):
                for fn in fs:
                    rel = os.path.relpath(os.path.join(dp, fn), ROOT).replace(os.sep, "/")
                    if fn.endswith(".html") and rel not in made:
                        warnings.append(f"孤兒頁（資料已不再產生）：{rel}")

    # 人物頁：日記日頁必須存在；日記內人名連結目標必須存在
    if not args.check:
        pids = {p["id"] for p in ppages}
        for p in ppages:
            for dd in pres[p["id"]]["days"]:
                if not os.path.exists(os.path.join(ROOT, f"diary/{dd[:4]}/{dd[5:]}.html")):
                    err(f"人物 {p['name']} 的日記日頁 {dd} 不存在")
        for fp in glob.glob(os.path.join(ROOT, "diary/*/*.html")):
            with open(fp, encoding="utf-8") as f:
                h = f.read()
            for pid in set(re.findall(r'class="pn" href="\.\./\.\./people/([^"]+)\.html"', h)):
                if pid not in pids:
                    err(f"日記連到不存在的人物頁 {pid}")

    for wmsg in warnings[:20]:
        print("注意：", wmsg)
    if len(warnings) > 20:
        print(f"注意：另有 {len(warnings) - 20} 條")
    if errors:
        for e in errors:
            print("錯誤：", e, file=sys.stderr)
        print(f"建置失敗：{len(errors)} 個錯誤", file=sys.stderr)
        sys.exit(1)
    print(f"建置完成：{len(site.written)} 頁，{len(works)} 篇作品，{len(collections)} 集")


if __name__ == "__main__":
    main()
