"""把 scripts/jianbiao_notes.py 的簡表補註寫入 data/years.json（src="簡表"），可重複執行。

須在 apply_cai.py 之後執行（apply_cai 會依月日重排全年補註）。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from apply_cai import make_note  # noqa: E402
from jianbiao_notes import NOTES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YEARS = os.path.join(ROOT, "data", "years.json")
SRC = "簡表"


def main():
    with open(YEARS, encoding="utf-8") as f:
        years = json.load(f)
    by = {e["year"]: e for e in years}
    for e in years:
        e["notes"] = [n for n in e.get("notes", []) if n.get("src") != SRC]
    for (y, when, text, cmp) in NOTES:
        n = make_note(y, when, text, cmp)
        n["src"] = SRC
        by[y]["notes"].append(n)
    for e in years:
        e["notes"].sort(key=lambda n: n.get("sort", "9999"))
    with open(YEARS, "w", encoding="utf-8") as f:
        json.dump(years, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("簡表補註", len(NOTES))


if __name__ == "__main__":
    main()
