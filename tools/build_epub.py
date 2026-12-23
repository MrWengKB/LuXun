#!/usr/bin/env python3
"""生成 luxun.epub：只收作品正文（全集 36 集、2701 篇），不含日記、書帳、年譜、小傳、人物等附屬頁面。

資料來源：data/works.json、data/collections.json，正文取自已建置的 works/<集>/<篇>.html 內的 <div class="text">
（與網站所見一致）。處理：
  * 指向被排除頁面（日記、年譜、人物等）的鏈接一律改為純文字，〈日記：…〉提示行刪除；
  * 註釋（<sup>[n]</sup> 與文末〈註〉清單）轉成雙向可點的 epub 內部鏈接；
  * 目錄頁、集頁、篇與篇之間的上一篇／下一篇皆為內部鏈接；
  * 保留底本出處的外部鏈接（維基文庫等，供署名）。

用法：python3 tools/build_epub.py [輸出路徑，預設 luxun.epub]
需要 lxml、Pillow。驗證：pip install epubcheck；epubcheck luxun.epub
"""
import copy
import datetime
import html as htmllib
import json
import os
import re
import sys
import uuid
import zipfile

from lxml import etree, html as lhtml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
TITLE = "魯迅全集"
SUBTITLE = "寒星闇故園"
BOOK_ID = "urn:uuid:5b0e7a52-6c1f-4f0e-9a43-luxun-quanji".replace("luxun-quanji", "000000000001")
NS = "http://www.w3.org/1999/xhtml"

CSS = """\
html { font-family: serif; }
body { margin: 0 .6em; line-height: 1.9; }
h1 { font-size: 1.5em; margin: 1.2em 0 .6em; text-align: center; }
h2 { font-size: 1.2em; margin: 1.4em 0 .5em; }
h3 { font-size: 1.05em; margin: 1.2em 0 .4em; }
p { margin: .6em 0; text-indent: 2em; text-align: justify; }
.meta { font-size: .85em; color: #555; margin: 0 0 1.5em; border-left: 3px solid #999; padding-left: .8em; }
.meta p { text-indent: 0; margin: .15em 0; text-align: left; }
.intro, .source, .nav, .toc p, .pn { text-indent: 0; }
.source { font-size: .8em; color: #555; margin-top: 2em; }
.nav { font-size: .9em; margin-top: 2em; border-top: 1px solid #ccc; padding-top: .6em; }
.nav a { text-decoration: none; }
.nav .nx { float: right; }
.zm { text-decoration: underline; }
.wv, .bk { text-decoration: underline; text-decoration-style: wavy; }
.verse { text-indent: 0; text-align: left; margin: 1em 0; padding-left: 1em; }
.bib, .centre, .center, .sign, .byline, .note, .right { text-indent: 0; }
.centre, .center { text-align: center; }
.sign, .byline, .right { text-align: right; }
.draft-note { background: #f2f2f2; border-left: 4px solid #000; padding: .5em 1em; text-indent: 0; }
.pgno { color: #666; font-size: .8em; }
h3.sub { margin-top: 1.4em; }
.dl-dd { text-indent: 2em; margin: .3em 0; }
blockquote { margin: 1em 2em; }
blockquote.letter { border-left: 3px solid #000; padding: .2em 1em; margin: 1em 0; }
blockquote.letter p { text-indent: 0; }
table { border-collapse: collapse; margin: 1em 0; width: 100%; }
th, td { border: 1px solid #000; padding: .3em .6em; vertical-align: top; text-align: left; }
th { white-space: nowrap; }
sup a, a.fnref { text-decoration: none; }
ol.notes { font-size: .9em; }
ol.notes li { margin: .4em 0; }
ul.toclist { list-style: none; padding-left: 0; }
ul.toclist li { margin: .25em 0; }
.cover { text-align: center; margin: 0; padding: 0; }
.cover img { max-width: 100%; max-height: 100%; }
"""


def esc(s):
    return htmllib.escape(s, quote=True)


def xhtml(title, body, cls="", css="../style.css"):
    return (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<!DOCTYPE html>\n'
        f'<html xmlns="{NS}" xmlns:epub="http://www.idpf.org/2007/ops" lang="zh-Hant" xml:lang="zh-Hant">\n'
        f'<head><meta charset="utf-8"/><title>{esc(title)}</title>'
        f'<link rel="stylesheet" type="text/css" href="{css}"/></head>\n'
        f'<body{" class=" + chr(34) + cls + chr(34) if cls else ""}>\n{body}\n</body>\n</html>\n'
    )


def inner_xml(el):
    """以 XML 序列化元素內容（不含外層標籤）。"""
    parts = [esc(el.text) if el.text else ""]
    for ch in el:
        s = etree.tostring(ch, encoding="unicode", method="xml", with_tail=False)
        s = s.replace(f' xmlns="{NS}"', "")
        parts.append(s)
        if ch.tail:
            parts.append(esc(ch.tail))
    return "".join(parts)


def unwrap(a):
    """把鏈接元素換成其內容（純文字）。"""
    parent = a.getparent()
    prev = a.getprevious()
    txt = a.text or ""
    if prev is not None:
        prev.tail = (prev.tail or "") + txt
    else:
        parent.text = (parent.text or "") + txt
    for ch in list(a):
        a.addprevious(ch)
    # 子節點被移到 a 前面，其 tail 已隨節點保留；a.tail 接在最後
    tail = a.tail or ""
    last = a.getprevious()
    if last is not None and last is not prev:
        last.tail = (last.tail or "") + tail
    elif prev is not None:
        prev.tail = (prev.tail or "") + tail
    else:
        parent.text = (parent.text or "") + tail
    parent.remove(a)


def clean_text(work_id, div):
    """回傳 (正文 XML 字串, 小節清單[(id, 標題)])。"""
    div = copy.deepcopy(div)
    # 刪除指向日記的提示行
    for p in div.xpath('.//p[@class="letter-diary"]'):
        p.getparent().remove(p)
    # 其餘站內鏈接一律去鏈接（外部鏈接也不留在正文內）
    for a in div.xpath(".//a"):
        unwrap(a)
    for el in div.iter():
        if not isinstance(el.tag, str):
            continue
        for k in list(el.attrib):
            if k.startswith("data-") or k in ("style", "onclick"):
                del el.attrib[k]
    # 小節 id 轉 ASCII
    secs = []
    for i, h in enumerate(div.xpath(".//h2[@id]")):
        sid = f"s{i + 1}"
        h.set("id", sid)
        secs.append((sid, "".join(h.itertext()).strip()))
    # 註釋：<sup>[n]</sup> ↔ 〈註〉之後 <ol> 的第 n 項
    note_ols = [ol for ol in div.xpath(".//ol") if ol.findall("li") and all((li.text or "").lstrip().startswith("↑") for li in ol.findall("li"))]
    for ol in note_ols[:1]:
        lis = ol.findall("li")
        ol.set("class", "notes")
        used = set()
        for sup in div.xpath(".//sup"):
            m = re.fullmatch(r"\[(\d+)\]", (sup.text or "").strip())
            if not m or len(sup):
                continue
            n = int(m.group(1))
            if not 1 <= n <= len(lis):
                continue
            ref_id = f"fr{n}" if n not in used else f"fr{n}x{len(used)}"
            used.add(n)
            sup.text = None
            a = etree.SubElement(sup, "a")
            a.set("href", f"#fn{n}")
            a.set("id", ref_id)
            a.set("class", "fnref")
            a.text = f"[{n}]"
            lis[n - 1].set("data-ref", ref_id)
        for n, li in enumerate(lis, 1):
            li.set("id", f"fn{n}")
            ref = li.attrib.pop("data-ref", None)
            if ref:
                back = etree.SubElement(li, "a")
                back.set("href", f"#{ref}")
                back.text = " ↩"
    # 舊式 <dl><dd> 縮排寫法（含巢狀錯誤）→ 一般 div，避免違反內容模型
    for el in div.xpath(".//dl|.//dd|.//dt"):
        el.set("class", "dl-" + el.tag)
        el.tag = "div"
    for sm in div.xpath(".//small[.//ol or .//ul or .//p]"):
        sm.tag = "div"
    # <p> 內不可含塊級元素：把其後內容拆出
    for p in div.xpath(".//p[.//ol or .//ul or .//table or .//div or .//blockquote]"):
        p.tag = "div"
    # 序列化
    body = inner_xml(div)
    return body, secs


def load_pages(works):
    out = {}
    for w in works:
        p = os.path.join(ROOT, "works", w["collection"], w["id"] + ".html")
        if not os.path.exists(p):
            raise SystemExit(f"缺少已建置頁面：{p}（請先執行 python3 scripts/build.py）")
        root = lhtml.parse(p).getroot()
        divs = root.xpath('//article//div[@class="text"]')
        if not divs:
            raise SystemExit(f"{p} 無正文")
        out[w["id"]] = divs[0]
    return out


def fmt_date(d):
    if not d:
        return ""
    try:
        p = [int(x) for x in d.split("-")]
    except ValueError:
        return d
    if len(p) == 1:
        return f"{p[0]}年"
    if len(p) == 2:
        return f"{p[0]}年{p[1]}月"
    return f"{p[0]}年{p[1]}月{p[2]}日"


def make_cover(path):
    """封面：只有「魯迅全集」四個大字，居中，無裝飾。"""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1600, 2400
    im = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(im)
    font_path = None
    for f in ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
              "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"):
        if os.path.exists(f):
            font_path = f
            break
    if not font_path:
        raise SystemExit("找不到 CJK 字體，無法生成封面")
    font = ImageFont.truetype(font_path, 330)
    t = "魯迅全集"
    l, tp, r, bt = d.textbbox((0, 0), t, font=font)
    d.text(((W - (r - l)) / 2 - l, (H - (bt - tp)) / 2 - tp), t, font=font, fill=(0, 0, 0))
    im.save(path, "PNG")


def main():
    out_path = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "luxun.epub"))
    colls = sorted(json.load(open(os.path.join(DATA, "collections.json"), encoding="utf-8")), key=lambda c: c["order"])
    works = json.load(open(os.path.join(DATA, "works.json"), encoding="utf-8"))
    by_coll = {}
    for w in works:
        by_coll.setdefault(w["collection"], []).append(w)
    for v in by_coll.values():
        v.sort(key=lambda w: w["order"])
    colls = [c for c in colls if c["id"] in by_coll]
    divs = load_pages(works)

    files = {}      # 路徑 → bytes
    manifest = []   # (id, href, media-type, properties)
    spine = []
    toc = []        # (層級結構) 供 nav

    def add_page(pid, href, title, body, cls=""):
        files["OEBPS/" + href] = xhtml(title, body, cls).encode("utf-8")
        manifest.append((pid, href, "application/xhtml+xml", ""))

    # 封面
    import tempfile
    tmp = tempfile.mkdtemp()
    cover_png = os.path.join(tmp, "cover.png")
    make_cover(cover_png)
    files["OEBPS/images/cover.png"] = open(cover_png, "rb").read()
    manifest.append(("cover-img", "images/cover.png", "image/png", "cover-image"))
    files["OEBPS/style.css"] = CSS.encode("utf-8")
    manifest.append(("css", "style.css", "text/css", ""))
    add_page("cover", "text/cover.xhtml", TITLE,
             '<div class="cover"><img src="../images/cover.png" alt="魯迅全集封面"/></div>', "cover")
    spine.append("cover")

    # 說明頁
    n_works = len(works)
    intro = (
        f'<h1>{TITLE}</h1>\n'
        f'<p class="intro">本書收錄魯迅作品正文共 {len(colls)} 集、{n_works} 篇：一九三八年版《魯迅全集》二十卷結構，加補遺與書信。'
        '不含日記、書帳、年譜、小傳、人物等附屬內容。</p>\n'
        '<p class="intro">正文錄自維基文庫（CC BY-SA 4.0）、虛閣網、中文馬克思主義文庫等，經繁體校訂；各篇末附底本出處。'
        '魯迅（1881–1936）著作已屬公有領域；維基文庫錄入稿以 CC BY-SA 4.0 授權，轉載須署名並以相同方式分享。</p>\n'
        '<p class="intro">網站「寒星闇故園」：<a href="https://mrwengkb.github.io/luxun/">https://mrwengkb.github.io/luxun/</a></p>\n'
        '<h2>目錄</h2>\n<ul class="toclist">\n'
        + "\n".join(f'<li><a href="c-{c["id"]}.xhtml">{esc(c["title"])}</a>（{len(by_coll[c["id"]])} 篇）</li>' for c in colls)
        + "\n</ul>"
    )
    add_page("intro", "text/intro.xhtml", "說明與目錄", intro)
    spine.append("intro")
    toc.append(("說明與目錄", "text/intro.xhtml", []))

    for c in colls:
        ws = by_coll[c["id"]]
        vol = f"（一九三八年版第 {c['vol1938']} 卷）" if c.get("vol1938") else "（補遺）" if c["id"].startswith("buyi") else ""
        lst = "\n".join(f'<li><a href="{w["id"]}.xhtml">{esc(w["title"])}</a></li>' for w in ws)
        cbody = (f'<h1>《{esc(c["title"])}》</h1>\n<p class="intro">{esc(c.get("intro", ""))}</p>\n'
                 f'<p class="intro">共 {len(ws)} 篇{vol}。</p>\n<ul class="toclist">\n{lst}\n</ul>\n'
                 '<p class="nav"><a href="intro.xhtml">↑ 總目錄</a></p>')
        add_page(f"c-{c['id']}", f"text/c-{c['id']}.xhtml", c["title"], cbody)
        spine.append(f"c-{c['id']}")
        children = []
        for i, w in enumerate(ws):
            body_xml, secs = clean_text(w["id"], divs[w["id"]])
            meta = []
            if w.get("written"):
                wr = w["written"]
                meta.append("寫作：" + esc(wr.get("display") or fmt_date(wr.get("date", ""))))
            if w.get("published"):
                pb = w["published"]
                s = fmt_date(pb.get("date", ""))
                if pb.get("venue"):
                    s += "　" + pb["venue"]
                if s:
                    meta.append("發表：" + esc(s))
            meta.append(f"收入：《{esc(c['title'])}》{vol}")
            if w.get("note"):
                meta.append("附註：" + esc(w["note"]))
            src = ""
            if w.get("source"):
                s = w["source"]
                src = f'<p class="source">底本：<a href="{esc(s["url"])}">{esc(s["name"])}</a>'
                if s.get("note"):
                    src += "；" + esc(s["note"])
                src += "</p>"
            prev = ws[i - 1] if i else None
            nxt = ws[i + 1] if i + 1 < len(ws) else None
            nav = '<p class="nav">'
            if prev:
                nav += f'<a rel="prev" href="{prev["id"]}.xhtml">← {esc(prev["title"])}</a>'
            nav += f' <a href="c-{c["id"]}.xhtml">《{esc(c["title"])}》目錄</a> '
            if nxt:
                nav += f'<a class="nx" rel="next" href="{nxt["id"]}.xhtml">{esc(nxt["title"])} →</a>'
            nav += "</p>"
            body = (f'<h1>{esc(w["title"])}</h1>\n<div class="meta">' + "".join(f"<p>{m}</p>" for m in meta) + "</div>\n"
                    f'<div class="text">\n{body_xml}\n</div>\n{src}\n{nav}')
            add_page(w["id"], f"text/{w['id']}.xhtml", w["title"], body)
            spine.append(w["id"])
            children.append((w["title"], f"text/{w['id']}.xhtml", [(t, f"text/{w['id']}.xhtml#{sid}", []) for sid, t in secs] if len(secs) > 1 else []))
        toc.append((f"《{c['title']}》", f"text/c-{c['id']}.xhtml", children))

    # nav.xhtml
    def render_toc(items, depth=0):
        s = "<ol>\n"
        for t, h, ch in items:
            s += f'<li><a href="{esc(h)}">{esc(t)}</a>'
            if ch:
                s += "\n" + render_toc(ch, depth + 1)
            s += "</li>\n"
        return s + "</ol>"

    nav_body = (f'<nav epub:type="toc" id="toc"><h1>目錄</h1>\n{render_toc(toc)}\n</nav>\n'
                '<nav epub:type="landmarks" hidden="hidden"><ol>'
                '<li><a epub:type="cover" href="text/cover.xhtml">封面</a></li>'
                
                '<li><a epub:type="bodymatter" href="text/intro.xhtml">正文</a></li></ol></nav>')
    files["OEBPS/nav.xhtml"] = xhtml("目錄", nav_body, css="style.css").encode("utf-8")
    manifest.append(("nav", "nav.xhtml", "application/xhtml+xml", "nav"))

    # toc.ncx（相容舊閱讀器）
    counter = [0]

    def ncx_points(items):
        s = ""
        for t, h, ch in items:
            counter[0] += 1
            n = counter[0]
            s += f'<navPoint id="n{n}" playOrder="{n}"><navLabel><text>{esc(t)}</text></navLabel><content src="{esc(h)}"/>'
            s += ncx_points(ch) + "</navPoint>\n"
        return s

    ncx = ('<?xml version="1.0" encoding="utf-8"?>\n<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">'
           f'<head><meta name="dtb:uid" content="{BOOK_ID}"/><meta name="dtb:depth" content="3"/>'
           '<meta name="dtb:totalPageCount" content="0"/><meta name="dtb:maxPageNumber" content="0"/></head>'
           f'<docTitle><text>{TITLE}</text></docTitle><navMap>\n{ncx_points(toc)}</navMap></ncx>')
    files["OEBPS/toc.ncx"] = ncx.encode("utf-8")
    manifest.append(("ncx", "toc.ncx", "application/x-dtbncx+xml", ""))

    today = datetime.date.today().isoformat()
    mani = "\n".join(
        f'<item id="{"i_" + esc(i)}" href="{esc(h)}" media-type="{m}"' + (f' properties="{p}"' if p else "") + "/>"
        for i, h, m, p in manifest)
    opf = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="zh-Hant">\n'
        '<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n'
        f'<dc:identifier id="bookid">{BOOK_ID}</dc:identifier>\n'
        f'<dc:title>{TITLE}</dc:title>\n<dc:creator>魯迅</dc:creator>\n<dc:language>zh-Hant</dc:language>\n'
        '<dc:publisher>寒星闇故園</dc:publisher>\n'
        '<dc:rights>魯迅著作已屬公有領域；維基文庫錄入稿以 CC BY-SA 4.0 授權。</dc:rights>\n'
        '<dc:source>https://github.com/mrwengkb/luxun</dc:source>\n'
        f'<meta property="dcterms:modified">{today}T00:00:00Z</meta>\n'
        '<meta name="cover" content="i_cover-img"/>\n'
        '</metadata>\n'
        f'<manifest>\n{mani}\n</manifest>\n'
        '<spine toc="i_ncx">\n'
        + "\n".join(f'<itemref idref="i_{esc(i)}"/>' for i in spine)
        + '\n</spine>\n<guide><reference type="cover" title="封面" href="text/cover.xhtml"/></guide>\n</package>\n'
    )
    files["OEBPS/content.opf"] = opf.encode("utf-8")
    files["META-INF/container.xml"] = (
        '<?xml version="1.0" encoding="utf-8"?>\n<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles></container>'
    ).encode("utf-8")

    with zipfile.ZipFile(out_path, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        for name in sorted(files):
            z.writestr(name, files[name], compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    print(f"{out_path}: {len(colls)} 集、{n_works} 篇，{os.path.getsize(out_path) / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
