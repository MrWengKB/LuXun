"""把 scripts/shishi_notes.py 的全國史事寫入 data/years.json 補註（src="史事"），每條附維基百科條目為依據。

可重複執行：重跑時先清除 src="史事" 的補註再寫入。條目名前加 "en:" 或 "ja:" 表示英文、日文維基百科，無前綴為中文維基百科。
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from shishi_notes import NOTES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YEARS = os.path.join(ROOT, "data", "years.json")
SRC = "史事"


def wiki(title):
    lang = "zh"
    if title[:3] in ("en:", "ja:"):
        lang, title = title[:2], title[3:]
    return {"lang": lang, "title": title, "url": f"https://{lang}.wikipedia.org/wiki/" + title.replace(" ", "_")}


def make(y, mo, d, text, title):
    n = {"src": SRC, "text": text}
    if mo and d:
        n.update(month=str(mo), sort=f"{mo:02d}{d:02d}", calendar="solar", display=f"{y}年{mo}月{d}日")
    elif mo:
        n.update(month=str(mo), sort=f"{mo:02d}00", calendar="solar", display=f"{y}年{mo}月")
    else:
        n.update(month="全年", sort="0000", calendar="season", display=f"{y}年")
    n["wiki"] = wiki(title)
    return n


def main():
    with open(YEARS, encoding="utf-8") as f:
        years = json.load(f)
    by = {e["year"]: e for e in years}
    for e in years:
        e["notes"] = [n for n in e.get("notes", []) if n.get("src") != SRC]
    for row in NOTES:
        y, mo, d, text, title = row[:5]
        by[y]["notes"].append(make(y, mo, d, text, title))
    for e in years:
        e["notes"].sort(key=lambda n: n.get("sort", "9999"))
    with open(YEARS, "w", encoding="utf-8") as f:
        json.dump(years, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"寫入 {len(NOTES)} 條史事補註")


if __name__ == "__main__":
    main()
