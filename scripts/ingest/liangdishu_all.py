"""《兩地書》第一至一三五信：據虛閣網（1933年原書正文）取信號、寄信人、信末日期與正文（已刪注釋）。
輸出 /tmp/lds_all.json。第一～三十五信屬集一，三十六～一一三信屬集二，一一四～一三五信屬集三。
"""
import html, re, json
import opencc
S2T = opencc.OpenCC("s2t")
CIRC = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
STRIP = " 　\xa0\r\t"
DIG = {c: i for i, c in enumerate("〇一二三四五六七八九")}


def cn(t):
    t = t.replace("廿", "二十").replace("卅", "三十")
    if "十" in t:
        a, _, b = t.partition("十")
        return (DIG[a] if a else 1) * 10 + (DIG[b] if b else 0)
    return int("".join(str(DIG[c]) for c in t))


def get(n):
    t = open(f"/tmp/lds/{n:03d}.htm", "rb").read().decode("gb18030", "replace")
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    t = re.sub(r"<br\s*/?>|</p>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", "", t))
    l = [x.strip(STRIP) for x in t.split("\n")]
    l = [x for x in l if x]
    body = []
    for x in l[3:]:
        if x.startswith("虚阁网(Xuges") or x.startswith("上一页") or x.startswith("【注释】") or x[0] in CIRC:
            break
        body.append(x)
    return S2T.convert(l[2]), body


NUMC = "〇一二三四五六七八九十廿卅"
P_MD = re.compile(rf"([{NUMC}]+)月([{NUMC}]+)")
P_MD2 = re.compile(rf"(?<![{NUMC}])([{NUMC}]+)，([{NUMC}]+)(?:[，。\s夜晚日]|$)")


def core(body):
    """去掉末尾編者說明行（「（其間缺…）」）。"""
    b = list(body)
    while b and re.match(r"^（[^）]*(缺|佚)[^）]*）$", b[-1]):
        b.pop()
    return b


SIG = re.compile(r"^(?:YOUR |你的|（[^）]*）)?(?:迅|鲁迅|L\.S|L\.|EL|H\.M|小鬼|学生|小学生|“老师”)")


def sig_date(body):
    """信末署名行（短行、含署名）上的 (月, 日)；取不到回 None。"""
    body = core(body)
    for x in reversed(body):
        if len(x) > 40 or not SIG.search(x):
            continue
        m = P_MD.search(x)
        if m:
            return cn(m.group(1)), cn(m.group(2)), "月日"
        m = P_MD2.search(x)
        if m:
            return cn(m.group(1)), cn(m.group(2)), "月，日"
        if "双十节" in x:
            return 10, 10, "月日"
        m = re.search(rf"([{NUMC}]+)日", x)
        if m:
            return None, cn(m.group(1)), "僅日"
    return None


def sender(no, body):
    body = core(body)
    sal = body[0] if body else ""
    if sal.startswith("广平"):
        return "魯迅"
    if re.match(r"(鲁迅|迅师|先生|MY)", sal):
        return "許廣平"
    sig = " ".join(x for x in body if len(x) <= 40 and SIG.search(x))
    if re.search(r"H\.M|小鬼|学生", sig):
        return "許廣平"
    return "魯迅"


if __name__ == "__main__":
    out = []
    for n in range(1, 136):
        no, body = get(n)
        sd = sig_date(body)
        out.append({"n": n, "no": no, "sender": sender(no, body), "sd": sd, "body": body})
    json.dump(out, open("/tmp/lds_all.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for o in out[:113]:
        print(o["n"], o["no"], o["sender"], o["sd"], "|", o["body"][-1][:24])


# 信末日期難以自動判讀者（日、月倒置，或僅有日）人工訂定
OVERRIDE = {1: (3, 11), 21: (5, 17), 37: (9, 6), 40: (9, 11), 46: (9, 26), 58: (10, 20), 75: (11, 18),
            95: (12, 16), 113: (1, 17)}


def final_dates(items):
    res = {}
    for o in items:
        n = o["n"]
        if n >= 114:
            continue
        md = OVERRIDE.get(n) or (o["sd"][0], o["sd"][1])
        mo, d = md
        y = 1925 if n <= 35 else (1926 if mo >= 8 else 1927)
        res[n] = f"{y}-{mo:02d}-{d:02d}"
    return res


def write():
    import os
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    items = []
    for n in range(1, 136):
        no, body = get(n)
        items.append({"n": n, "no": no, "body": body, "sd": sig_date(body), "sender": sender(no, body)})
    fd = final_dates(items)
    l3 = {}
    sys_path = os.path.dirname(os.path.abspath(__file__))
    import importlib.util
    spec = importlib.util.spec_from_file_location("l3", os.path.join(sys_path, "liangdishu3.py"))
    m3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(m3)
    meta = []
    for o in items:
        n = o["n"]
        if n >= 114:
            snd, date = m3.LETTERS3[o["no"]]
            work = "liangdishu-003"
        else:
            snd, date = o["sender"], fd[n]
            work = "liangdishu-001" if n <= 35 else "liangdishu-002"
        meta.append({"work": work, "no": o["no"], "sender": snd, "date": date})
    json.dump(meta, open(os.path.join(root, "data/review/liangdishu-letters.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for work, lo, hi in (("liangdishu-001", 1, 35), ("liangdishu-002", 36, 113)):
        parts = []
        for o in items:
            if lo <= o["n"] <= hi:
                parts.append(f'<h2>{o["no"]}</h2>')
                for l in o["body"]:
                    l = re.sub("[" + CIRC + "]", "", l)
                    parts.append("<p>" + S2T.convert(l).strip() + "</p>")
                parts.append("")
        open(os.path.join(root, f"data/texts/liangdishu/{work}.html"), "w", encoding="utf-8").write("\n".join(parts) + "\n")
    p = os.path.join(root, "data/works.json")
    ws = json.load(open(p, encoding="utf-8"))
    for w in ws:
        if w["id"] in ("liangdishu-001", "liangdishu-002"):
            w["source"] = {"name": "虛閣網（《兩地書》原書正文，已刪注釋）", "url": "https://www.xuges.com/xdmj/luxun/lds/index.htm",
                           "note": "第一至三十五信" if w["id"].endswith("001") else "第三十六至一一三信"}
    json.dump(ws, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(meta), "信")


if __name__ == "__main__" and "--write" in __import__("sys").argv:
    write()
