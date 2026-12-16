"""簡體版頁面產生：把已渲染的繁體 HTML 以 OpenCC t2s 轉成簡體，輸出到 s/ 之下。

只轉文字節點與少數文字屬性（alt、title、content、placeholder、aria-label）；
id、錨點、href、data-* 與 <script>／<style> 內容一律不動，所以頁內錨點、連結與 Pagefind 不受影響。
資源路徑（樣式、腳本、圖片）因頁面多一層 s/，要補一個 ../；頁面連結維持原樣（s/ 下有同構的頁面）。

專名覆寫表 data/s_overrides.json：{"繁體詞": "簡體詞"}，於 OpenCC 之前以佔位符保護，
用來處理 OpenCC 一對多轉錯的詞（目前不需要，保留作人工修正入口）。
"""
from __future__ import annotations

import json
import os
import re

import opencc

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_t2s = opencc.OpenCC("t2s")

try:
    with open(os.path.join(ROOT, "data", "s_overrides.json"), encoding="utf-8") as f:
        OVERRIDES = {k: v for k, v in json.load(f).items() if not k.startswith("_")}
except FileNotFoundError:
    OVERRIDES = {}
_OV_RE = re.compile("|".join(map(re.escape, sorted(OVERRIDES, key=len, reverse=True)))) if OVERRIDES else None

_TAG = re.compile(r"(<!--.*?-->|<[^>]+>)", re.S)
_TEXT_ATTR = re.compile(r'(\s(?:alt|title|content|placeholder|aria-label)=)(")([^"]*)"')
_URL_ATTR = re.compile(r'(\s(?:href|src|srcset|action)=")([^"]*)"')
_SKIP_OPEN = re.compile(r"<(script|style)\b", re.I)
_SKIP_CLOSE = re.compile(r"</(script|style)\s*>", re.I)


# 魯迅用字中「著」「着」是兩個字，簡繁轉換、檢索展開都各自獨立，一律不轉換、不互通。
PROTECT = "着著"
_PROTECT_RE = re.compile("[" + PROTECT + "]")


def t2s(s: str) -> str:
    if not s or s.isascii():
        return s
    if _PROTECT_RE.search(s):
        parts = re.split("([" + PROTECT + "])", s)
        return "".join(p if p in PROTECT and len(p) == 1 else t2s(p) for p in parts)
    if _OV_RE:
        keep = []

        def hold(m):
            keep.append(OVERRIDES[m.group(0)])
            return f"{len(keep) - 1}"
        s = _OV_RE.sub(hold, s)
        s = _t2s.convert(s)
        return re.sub("(\\d+)", lambda m: keep[int(m.group(1))], s)
    return _t2s.convert(s)


def _is_page(url: str) -> bool:
    p = re.split(r"[?#]", url, 1)[0]
    return p == "" or p.endswith(".html") or p.endswith("/")


def _fix_url(url: str) -> str:
    u = url.strip()
    if not u or re.match(r"(?:[a-z][a-z0-9+.-]*:|//|#)", u, re.I):
        return url
    return url if _is_page(u) else "../" + url


def _fix_urls(tag: str) -> str:
    if "data-script" in tag:  # 簡繁切換連結已自行算好路徑
        return tag

    def rep(m):
        name, val = m.group(1), m.group(2)
        if name.strip().startswith("srcset"):
            parts = []
            for item in val.split(","):
                it = item.strip()
                if it:
                    u, _, d = it.partition(" ")
                    parts.append((_fix_url(u) + (" " + d if d else "")))
            return name + ", ".join(parts) + '"'
        return name + _fix_url(val) + '"'
    return _URL_ATTR.sub(rep, tag)


def to_simplified_page(html: str) -> str:
    """整頁 HTML 轉簡體並調整資源路徑。"""
    out = []
    skipping = False
    for part in _TAG.split(html):
        if not part:
            continue
        if part.startswith("<!--"):
            out.append(part)
        elif part.startswith("<"):
            if _SKIP_OPEN.match(part):
                skipping = True
            elif _SKIP_CLOSE.match(part):
                skipping = False
            tag = _TEXT_ATTR.sub(lambda m: m.group(1) + '"' + t2s(m.group(3)) + '"', part)
            tag = _fix_urls(tag)
            if tag.startswith("<html"):
                tag = tag.replace('lang="zh-Hant"', 'lang="zh-Hans"')
            out.append(tag)
        else:
            out.append(part if skipping else t2s(part))
    return "".join(out)


def text_chars(html: str) -> set[str]:
    """文字節點中的 CJK 字集，用來產生檢索字表。"""
    s = set()
    for part in _TAG.split(html):
        if part and not part.startswith("<"):
            s.update(c for c in part if "㐀" <= c <= "鿿" or c >= "\U00020000")
    return s


def fold_table(chars: set[str]):
    """檢索／摘要轉換用字表。
    T2S：繁→簡 單字映射（只收單字對單字者，供前端把摘要轉成簡體顯示）。
    R：簡→繁 擴展表。鍵為簡體字，值為本站實際出現過、並可化為該簡體字的字（含其自身）。
    """
    T2S, rev = {}, {}
    for c in sorted(chars):
        s = c if c in PROTECT else _t2s.convert(c)
        if len(s) != 1:
            continue
        if s != c:
            T2S[c] = s
        rev.setdefault(s, set()).add(c)
    R = {s: s + "".join(sorted(cs - {s}, key=ord)) for s, cs in rev.items() if cs - {s}}
    return T2S, R
