"""產生或更新 data/years.json（1881–1936，共 56 筆）。

只改計算欄位（朝代、年號、干支、虛歲），保留既有的 xu / notes 等人工資料。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import lxcal  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(ROOT, "data", "years.json")


def main():
    old = {}
    if os.path.exists(PATH):
        with open(PATH, encoding="utf-8") as f:
            old = {e["year"]: e for e in json.load(f)}
    out = []
    for y in range(lxcal.FIRST_YEAR, lxcal.LAST_YEAR + 1):
        r = lxcal.reign(y)
        e = old.get(y, {})
        rec = {
            "year": y,
            "dynasty": r["dynasty"],
            "reign": r["reign"],
            "reignYear": r["reignYear"],
            "ganzhi": lxcal.ganzhi(y),
            "age": lxcal.age(y),
            "xu": e.get("xu", ""),
            "notes": e.get("notes", []),
        }
        for k, v in e.items():
            rec.setdefault(k, v)
        out.append(rec)
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"years.json: {len(out)} 筆")


if __name__ == "__main__":
    main()
