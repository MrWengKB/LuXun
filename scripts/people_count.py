# -*- coding: utf-8 -*-
"""人物在日記中的出現統計。用法：python3 scripts/people_count.py [--report]
讀 data/people/aliases.json，掃 data/diary/*.json；別名以最長優先匹配，
被較長別名吃掉的字不重複計（如「二弟婦」不算「二弟」）。"""
import json, glob, os, re, sys, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 不屬於任何人物、但含別名字串的詞：先行遮蔽
MASK = ["《母親》", "內山書店", "三弟婦", "二弟婦", "丸善"]
def load():
    pe = json.load(open(os.path.join(ROOT, "data/people/aliases.json"), encoding="utf-8"))
    days = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data/diary/*.json"))):
        for x in json.load(open(f, encoding="utf-8"))["days"]:
            days.append((x["date"], x["text"]))
    return pe, days
def compile_aliases(pe):
    amap = {}   # 別名 -> [(人物 id, from, to, neg)]
    for p in pe:
        for a in p["aliases"]:
            r = a if isinstance(a, dict) else {"a": a}
            amap.setdefault(r["a"], []).append((p["id"], r.get("from", ""), r.get("to", "9999"), r.get("neg")))
    for m in MASK:
        amap.setdefault(m, [(None, "", "9999", None)])
    rx = re.compile("|".join(re.escape(a) for a in sorted(amap, key=len, reverse=True)))
    return amap, rx
def scan(pe, days):
    amap, rx = compile_aliases(pe)
    res = {p["id"]: {"n": 0, "days": [], "alias": collections.Counter()} for p in pe}
    def pick(a, d, rest):
        for pid, lo, hi, neg in amap[a]:
            if lo <= d <= hi + "~" and not (neg and re.match(neg, rest)):
                return pid
        return None
    for d, t in days:
        seen = set()
        for m in rx.finditer(t):
            pid = pick(m.group(0), d, t[m.end():m.end() + 3])
            if pid is None: continue
            r = res[pid]; r["n"] += 1; r["alias"][m.group(0)] += 1
            if pid not in seen: seen.add(pid); r["days"].append(d)
    return res
if __name__ == "__main__":
    pe, days = load(); res = scan(pe, days)
    rows = sorted(pe, key=lambda p: -res[p["id"]]["n"])
    for p in rows:
        r = res[p["id"]]
        print(r["n"], len(r["days"]), p["cat"], p["name"], dict(r["alias"].most_common(4)))
