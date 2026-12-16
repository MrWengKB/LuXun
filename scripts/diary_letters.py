"""日記句內書信連結：把已配對的書信連結掛在句中的「寄某某信」「去年十二月二十六日發」等詞組上，
並去掉緊接其後的括號序號（如「（14）」）。只在渲染時處理，不改 data/diary；序號只在連結成功後才去掉。

配對來源：data/review/shuxin-diary-links.json、letter-diary-links.json（status 為 auto／confirmed 者）。
未配對而仍帶序號的句子由 build.py 列入 data/review/diary-serials.json。
標記字元：\\ue000 url \\ue001 詞組 \\ue002，由 render_marks() 換成 <a>。
"""
from __future__ import annotations

import re

SERIAL = r"[（(]\s*(?:[〇一二三四五六七八九十廿卅百伍]+|\d+|[甲乙丙])\s*[A-Za-z甲乙丙]?\s*[）)]"
SENT = re.compile(r"[^。；]+[。；]?")
_SEND = re.compile(r"[寄復致託][^，。；（(]{0,14}?信")
_RECV = re.compile(r"得[^，。；（(]{0,14}?信")
MARK = re.compile("([^]*)(.*?)", re.S)


def _phrase(sent, sender_is_lu):
    """句內該掛連結的位置 (start, end)，找不到回 None。
    一律掛在「寄／復／致／託…信」或「得…信」的「信」字上；整句沒有「信」字、以「…發」收尾者，才掛在「…發」詞組。"""
    m = (_SEND if sender_is_lu else _RECV).search(sent) or _SEND.search(sent) or _RECV.search(sent)
    if m:
        return (m.end() - 1, m.end())
    m = re.search(r"[^，。；、（(]{1,16}發", sent)
    return m.span() if m else None


def inline(text, links):
    """links: [{sentence, url, sender_is_lu}]。回傳 (加標記文字, 已連結句集合)。
    連結成功後，才去掉該句中緊接詞組的括號序號（收信者為該句內第一個括號序號，通常在「…發」之後）。"""
    edits, done = [], set()   # (a, b, url or None, text)
    for lk in links:
        sent = lk["sentence"]
        i = text.find(sent)
        if i < 0:
            continue
        sp = _phrase(sent, lk["sender_is_lu"])
        if not sp:
            continue
        a, b = i + sp[0], i + sp[1]
        if any(not (b <= x or a >= y) for x, y, _, _ in edits):
            continue
        m = re.search(SERIAL, text[b:i + len(sent)])
        if m and "信" in text[b:b + m.start()]:   # 序號屬於後面另一封信
            m = None
        new = [(a, b, lk["url"], text[a:b])]
        if m:
            ra, rb = b + m.start(), b + m.end()
            if any(not (rb <= x or ra >= y) for x, y, _, _ in edits):
                continue
            new.append((ra, rb, None, ""))
        edits += new
        done.add(sent)
    edits.sort()
    out, pos = [], 0
    for a, b, url, phrase in edits:
        out.append(text[pos:a])
        if url:
            out.append("\ue000" + url + "\ue001" + phrase + "\ue002")
        pos = b
    out.append(text[pos:])
    return "".join(out), done


def render_marks(html, prefix):
    """標記 → <a class="letter-inline">；詞組內若已有人名連結等 <a>，先拆掉以免巢狀。"""
    def sub(m):
        inner = re.sub(r"</?a\b[^>]*>", "", m.group(2))
        return '<a class="letter-inline" href="%s%s">%s</a>' % (prefix, m.group(1), inner)
    return MARK.sub(sub, html)


_LETTERISH = re.compile(r"[信函箋片發]")


def strip_serials(text):
    """未能連到本站書信的信件括號編號（日記裡的信號，如（14）（一）（24A）（十七甲））一併去掉，只在渲染時處理。
    只動「以括號圍住的純編號」且所在句含信／函／箋／片／發者；緊接《》書名之後的（四）（十）等卷期不動，
    （四月分）（第一集）（京都六）等非純編號括號也不動。回傳 (新文字, [被去掉的編號括號])。"""
    removed = []
    out = []
    for sent in SENT.findall(text):
        if _LETTERISH.search(sent):
            def sub(m):
                if m.start() and sent[m.start() - 1] in "》」』":
                    return m.group(0)
                removed.append(m.group(0))
                return ""
            sent = re.sub(SERIAL, sub, sent)
        out.append(sent)
    return "".join(out), removed
