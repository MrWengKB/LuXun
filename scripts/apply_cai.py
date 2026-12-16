"""把蔡輝振簡譜的事實（scripts/cai_notes.py）寫入 data/years.json 補註，
並依蔡譜修正作品繫年、補作品寫作／發表資料，輸出 data/review/cai.json。

可重複執行：補註以 src="蔡譜" 標記，重跑時先清除再寫入；作品修正為冪等設定。
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import lxcal  # noqa: E402
from cai_notes import NOTES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")


def jl(name):
    with open(os.path.join(D, name), encoding="utf-8") as f:
        return json.load(f)


def js(name, obj):
    with open(os.path.join(D, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")


SEASON_SORT = {"春": "0300", "夏": "0600", "夏秋間": "0700", "秋": "0900", "冬": "1200", "全年": "0000"}
DOUBT_WORDS = ("待核", "待考", "疑", "不合", "矛盾", "相差", "不同", "略異", "不一", "數目")


def diary_dates(y):
    p = os.path.join(D, "diary", f"{y}.json")
    if not os.path.exists(p):
        return set()
    return {x["date"] for x in jl(f"diary/{y}.json")["days"]}


def make_note(y, when, text, cmp):
    n = {"src": "蔡譜", "text": text}
    m = re.fullmatch(r"(\d+)(?:-(\d+))?(?:/(\d+))?", when)
    if m:
        a, b, d = (int(x) if x else None for x in m.groups())
        if d:
            n.update(month=str(a), sort=f"{a:02d}{d:02d}", calendar="solar", display=f"{y}年{a}月{d}日")
            iso = f"{y}-{a:02d}-{d:02d}"
            if iso in diary_dates(y):
                n["diary"] = iso
        elif b:
            n.update(month=f"{a}-{b}", sort=f"{a:02d}00", calendar="solar", display=f"{y}年{a}–{b}月")
        else:
            n.update(month=str(a), sort=f"{a:02d}00", calendar="solar", display=f"{y}年{a}月")
    else:
        n.update(month=when, sort=SEASON_SORT[when], calendar="season",
                 display=f"{y}年" if when == "全年" else f"{y}年{when}")
    if cmp:
        key = "flag" if any(w in cmp for w in DOUBT_WORDS) else "xcheck"
        n[key] = cmp
    return n


# 補註的維基百科依據連結（月日鍵同 cai_notes.py）
_KL = {"lang": "zh", "title": "江南礦務鐵路學堂", "url": "https://zh.wikipedia.org/wiki/江南矿务铁路学堂"}
_LX = {"lang": "zh", "title": "魯迅", "url": "https://zh.wikipedia.org/wiki/鲁迅"}
WIKI = {(1898, "11"): _KL, (1898, "12"): _KL, (1899, "2"): _KL, (1906, "1"): _LX, (1906, "7/26"): _LX}


def apply_notes(years):
    by = {e["year"]: e for e in years}
    for e in years:
        e["notes"] = [n for n in e.get("notes", []) if n.get("src") != "蔡譜"]
    cnt = 0
    for (y, when, text, cmp) in NOTES:
        n = make_note(y, when, text, cmp)
        if (y, when) in WIKI and (WIKI[(y, when)]["title"] != "江南礦務鐵路學堂" or "礦" in text or "水師" in text):
            n["wiki"] = WIKI[(y, when)]
        by[y]["notes"].append(n)
        cnt += 1
    for e in years:
        e["notes"].sort(key=lambda n: n.get("sort", "9999"))
    return cnt


# ---------------- 作品修正 ----------------
S_CAI = "蔡譜"


def W(date, source, cal="solar", display=None):
    r = {"date": date, "calendar": cal, "source": source}
    if display:
        r["display"] = display
    return r


def P(date, venue=None, source=S_CAI):
    r = {"date": date, "source": source}
    if venue:
        r["venue"] = venue
    return r


# id: dict(year, basis, written, published, yearNote)
PATCH = {
    # 小說與早期作品：補發表刊物卷期（蔡譜）
    "nahan-002": dict(published=P("1918-05", "新青年 4卷5號")),
    "fen-006": dict(published=P("1918-08", "新青年")),
    "refeng-009": dict(published=P("1919-01", "新青年 6卷1號", "蔡譜、許譜")),
    "nahan-003": dict(published=P("1919-04", "新青年 6卷4號")),
    "nahan-004": dict(published=P("1919-05", "新青年 6卷5號")),
    "nahan-005": dict(year=1919, basis="written",
                      written=W("1919-06", "蔡譜：六月末或七月初", display="1919年6月末或7月初"),
                      published=P("1919-10", "新潮 2卷1號"),
                      yearNote="《吶喊》本文末署「一九二〇年六月」，但本篇已於1919年10月刊於《新潮》，署期有誤；依蔡譜改繫1919年。"),
    "nahan-006": dict(year=1919, basis="written", written=W("1919-11", S_CAI),
                      published=P("1919-12", "晨報副刊·周年紀念增刊"),
                      yearNote="《吶喊》本文末署「一九二〇年七月」，注明初次發表時無此署；依蔡譜與發表年改繫1919年（原為估定1920）。"),
    "fen-007": dict(published=P("1919-10", "新青年 6卷6號")),
    "nahan-008": dict(written=W("1920-08", "蔡譜：八月寫成", display="1920年8月"),
                      published=P("1920-09", "新青年 8卷1號"),
                      yearNote="《吶喊》本文末署「一九二〇年十月」，但本篇已於1920年9月刊出，署期有誤；寫作月份依蔡譜。"),
    "nahan-007": dict(published=P("1920-10", "時事新報·學燈")),
    "nahan-009": dict(published=P("1921-05", "新青年 9卷1號")),
    "nahan-010": dict(published=P("1921-12", "晨報副刊（連載至1922年2月12日）")),
    "refeng-031": dict(basis="published", published=P("1922-02", None)),
    "nahan-011": dict(published=P("1922-09", "小說月報 13卷9號")),
    "nahan-012": dict(published=P("1922-07", "東方雜誌 19卷13號")),
    "nahan-013": dict(published=P("1922-10", "晨報副刊")),
    "nahan-014": dict(published=P("1922-12", "婦女雜誌 8卷12號")),
    "nahan-015": dict(published=P("1922-12", "小說月報 13卷12號")),
    "gushixinbian-002": dict(published=P("1922-12", "晨報副刊·周年紀念增刊（原題〈不周山〉）")),
    "panghuang-001": dict(published=P("1924-03", "東方雜誌 21卷6號")),
    "panghuang-011": dict(published=P("1924-05", "小說月報 15卷5號")),
    "panghuang-004": dict(published=P("1924-03", "婦女雜誌 10卷3號")),
    "panghuang-010": dict(published=P("1924-03", "晨報副刊")),
    "panghuang-006": dict(published=P("1925-03", "北京民國日報·副刊")),
    "panghuang-009": dict(published=P("1925-04", "語絲 22期")),
    "panghuang-008": dict(published=P("1925-05", "語絲 26期")),
    "panghuang-002": dict(published=P("1926-02", "莽原 3期")),
    "panghuang-003": dict(published=P("1925-11", "語絲 54期")),
    "fen-011": dict(published=P("1924-11", "語絲 創刊號")),
    "gushixinbian-003": dict(published=P("1927-01", "莽原 2卷2期")),
    "gushixinbian-006": dict(published=P("1927-04", "莽原 2卷8、9期（原題〈眉間尺〉）")),
    # 「估」篇目
    "fen-009": dict(basis="written", written=W("1923-12", "蔡譜：十二月在北京女子高等師範學校講演"),
                    yearNote="原為依集內編次估定；蔡譜記1923年12月講演。"),
    "fen-010": dict(year=1924, basis="written", written=W("1924-01", "蔡譜：一月在北京師範大學講演"),
                    yearNote="原估定為1923年；蔡譜記1924年1月講演，改繫1924年。"),
    "fen-025": dict(year=1926, basis="written", written=W("1926-11-11", "文末署"),
                    yearNote="原估定為1925年；文末署「一九二六，一一，一一」，改繫1926年。"),
    "huagaixu-029": dict(basis="written", written=W("1926-10-14", "文末署月日，年據集內編次推定")),
    "huagaixu-036": dict(year=1927, basis="written", written=W("1927-01-16", "文末署月日，年據日記推定"),
                         yearNote="原估定為1926年；文末署「一月十六夜，海上」，日記1927年1月16日「午發廈門」，故為1927年。"),
    "sanxian-031": dict(year=1929, basis="written", written=W("1929-09-15", "文末署"),
                        yearNote="原估定為1928年；文末署「一九二九年九月十五日，校訖記」，改繫1929年。"),
    "erxin-010": dict(year=1931, basis="written", written=W("1931-11-05", "文末署月日，年據集內編次推定"),
                      yearNote="原估定為1930年；文末署「十一月五日」，依《二心集》編次在1931年各篇之後，改繫1931年。"),
    "erxin-020": dict(year=1931, basis="written", written=W("1931-12-28", "文末署"),
                      yearNote="原估定為1930年；文末署「一九三一，十二，二八」，改繫1931年。"),
    "erxin-022": dict(year=1931, basis="written", written=W("1931", S_CAI + "：列於1931年條，月日不詳"),
                      yearNote="原估定為1930年；蔡譜把本篇列於1931年（1月左聯五作家遇難之後），改繫1931年，月日不詳。"),
    "nanqiang-005": dict(basis="written", written=W("1932-09-09", "文末署")),
    "weiziyou-018": dict(basis="written", written=W("1933-03-19", "文末署月日，年據集內編次推定")),
    "nanqiang-021": dict(basis="written", written=W("1933-04-11", "文末署月日，年據集內編次推定")),
    "nanqiang-022": dict(basis="written", written=W("1933-04-11", "文末署月日，年據集內編次推定")),
    "nanqiang-052": dict(basis="written", written=W("1933-12-28", "文末署")),
    "zhunfengyue-048": dict(basis="written", written=W("1933-10-01", "文末署月日，年據集內編次推定")),
    "bianwen-026": dict(basis="written", written=W("1934-05-24", "文末署月日，年據集內編次推定")),
    "bianwen-028": dict(basis="written", written=W("1934-06-03", "文末署月日，年據集內編次推定")),
    "qiejieting2-044": dict(basis="written", written=W("1935-11-20", "文末署月日，年據集內編次推定")),
    "qiejieting2-047": dict(basis="written", written=W("1935-12-18", "文末署「十二月十八——十九夜」，年據集內編次推定")),
    "buyi-yiwen-036": dict(year=1931, basis="written", written=W("1931-12-03", "文末署"),
                           yearNote="原估定為1929年；文末署「一九三一年十二月三日」，改繫1931年。"),
    "buyi-jiwai-023": dict(basis="written", written=W("1918-08-03", "文末署「七年八月三日重閱記之」（民國七年）")),
    "buyi-jiwai-031": dict(year=1922, basis="written", written=W("1922-08-03", "文末署「十一年八月三日」（民國十一年）"),
                           yearNote="原估定為1921年；文末署民國十一年（1922）八月三日，改繫1922年。"),
    "buyi-jiwai-042": dict(basis="written", written=W("1925-09-10", "文末署")),
    "buyi-jiwai-074": dict(basis="written", written=W("1930-09-01", "文末署")),
    "buyi-jiwai-093": dict(basis="written", written=W("1934-09-03", "文末署月日，戌年即1934年")),
    "buyi-jiwai-094": dict(basis="written", written=W("1934-09-03", "文末署月日，年據同批題跋推定")),
    "buyi-jiwai-095": dict(basis="written", written=W("1934-09", "文末署「狗兒年……九月重裝並記」，年據同批題跋推定")),
    "buyi-jiwai-096": dict(basis="written", written=W("1934-09", "文末署「成年九月」，年據同批題跋推定")),
    "buyi-jiwai-099": dict(basis="written", written=W("1934-12-09", "文末署「成年冬十二月九日」，戌年即1934年")),
    "buyi-jiwai-111": dict(basis="written",
                           written=W("1909-04", "文末署「己酉三月」（農曆）→1909年4–5月", cal="lunar", display="1909年4–5月（農曆己酉三月）")),
    "buyi-jiwai-028": dict(basis="published", published=P("1919-08", "國民公報·新文藝（署名神飛，連載至9月）"),
                           yearNote="原為估定；蔡譜記1919年8至9月發表於《國民公報》「新文藝」欄，署名「神飛」。"),
    # 其他：蔡譜補充
    "jiwaijishiyi-001": dict(year=1911, basis="written",
                             written=W("1911", "許譜、蔡譜：冬寫成", display="1911年冬"),
                             published=P("1913-04-25", "小說月報 4卷1號（署名周逴）", "許譜、蔡譜"),
                             yearNote="原依集內標題繫1912年；許譜與蔡譜均記1911年冬寫成，1913年4月25日才發表，改繫1911年。"),
    "jiwaiji-001": dict(published=P("1903-06", "浙江潮 5期")),
    "jiwaiji-002": dict(published=P("1903-10", "浙江潮 8期")),
    "buyi-jiwai-012": dict(published=P("1903-10", "浙江潮 8期", "據注釋所記首次發表日期；刊物卷期據蔡譜")),
    "nanqiang-015": dict(basis="written", written=W("1933-02", S_CAI + "：二月作")),
    "qiejieting-019": dict(basis="written", written=W("1934-08", S_CAI + "：八月作"),
                           yearNote="原依集內年份標題繫年；蔡譜記1934年8月作，同年。"),
    "qiejieting-003": dict(basis="written", written=W("1934-03", S_CAI + "：三月作")),
    "qiejietingmo-011": dict(written=W("1936-08", S_CAI + "：八月作")),
    "qiejietingmo-014": dict(written=W("1936-10-17", S_CAI + "：十月十七日開始寫作，未完")),
    "erxin-025": dict(written=W("1931-07", S_CAI + "、許譜：七月在社會科學研究會講演"),
                      published=P("1931-10-27", None, "維基文庫篇首日期")),
}

TR_PATCH = {
    "tr-06": dict(year=1920, yearBasis="written", date="1920-10", note="譯成於1920年10月（許譜、蔡譜）；《魯迅譯著書目》列於1921年，為出版年"),
    "tr-07": dict(year=1920, yearBasis="written", date="1920-01", note="譯成於1920年1月（許譜、蔡譜）；1922年商務印書館出版"),
    "tr-09": dict(year=1922, yearBasis="written", date="1922-05", note="譯成於1922年5月（許譜、蔡譜）；次年出版"),
    "tr-10": dict(date="1924-10", note="譯畢於1924年10月；12月由新潮社出版（蔡譜）"),
    "tr-11": dict(year=1925, yearBasis="written", date="1925-12", note="譯成於1925年12月（許譜、蔡譜），蔡譜並記12月未名社出版"),
    "tr-12": dict(yearBasis="written", date="1928-04", note="譯畢於1928年4月；1929年5月由北新書局出版（蔡譜）"),
    "tr-18": dict(year=1928, yearBasis="written", date="1928-02", note="譯畢於1928年2月；1929年由北新書局出版（蔡譜）；1938年版題作《近代美術思潮論》"),
    "tr-19": dict(yearBasis="written", date="1929-04", note="譯畢於1929年4月；6月由大江書鋪出版（蔡譜）"),
    "tr-22": dict(yearBasis="written", date="1929-02", note="譯畢於1929年2月；4月由大江書鋪出版（蔡譜）"),
    "tr-23": dict(year=1929, yearBasis="written", date="1929-08", note="譯畢於1929年8月；10月由水沫書店出版（蔡譜、許譜）"),
    "tr-21": dict(yearBasis="written", date="1930-05", note="譯完於1930年5月；7月由光華書局出版（蔡譜）"),
    "tr-25": dict(yearBasis="written", date="1930-08", note="譯畢於1930年8月（蔡譜、許譜）；1933年2月由神州國光社出版"),
    "tr-26": dict(year=1930, yearBasis="written", date="1930-12", note="譯成於1930年12月（蔡譜）；1931年9月由大江書鋪出版"),
    "tr-29": dict(year=1932, yearBasis="written", date="1932-09", note="1932年9月編訖並作前記、後記（蔡譜、許譜）；1933年由良友圖書公司出版"),
    "tr-30": dict(year=1932, yearBasis="written", date="1932-09", note="1932年9月編訖並作前記、後記（蔡譜、許譜）；1933年由良友圖書公司出版",
                  published={"year": 1933, "publisher": "1933年上海良友圖書公司"}),
    "tr-15": dict(date="1935-01", note="1935年1月譯畢（許譜、蔡譜）；7月由生活書店出版"),
    "tr-01": dict(date="1903-10", note="1903年10月東京進化社出版（蔡譜）；許譜記是年秋譯畢"),
    "tr-02": dict(date="1903-12", note="前兩回載於1903年12月《浙江潮》第十期（蔡譜）；全譯本1906年出版"),
}


def apply_works(works, review):
    byid = {w["id"]: w for w in works}
    changed = []
    for wid, p in PATCH.items():
        w = byid.get(wid)
        if not w:
            review["missingIds"].append(wid)
            continue
        before = (w["year"], w["yearBasis"])
        if "year" in p:
            w["year"] = p["year"]
        if "basis" in p:
            w["yearBasis"] = p["basis"]
        if "written" in p:
            w["written"] = p["written"]
        if "published" in p:
            old = w.get("published") or {}
            new = dict(p["published"])
            # 已有更精確日期（含日）者保留其日期與出處，只補刊物卷期
            if len(old.get("date", "")) > len(new["date"]):
                new["date"], new["source"] = old["date"], old.get("source", new["source"])
            w["published"] = new
        if "yearNote" in p:
            w["yearNote"] = p["yearNote"]
        if before != (w["year"], w["yearBasis"]):
            changed.append({"id": wid, "title": w["title"], "from": {"year": before[0], "basis": before[1]},
                            "to": {"year": w["year"], "basis": w["yearBasis"]}})
    review["worksChanged"] = changed


def apply_tr(trs, review):
    byid = {t["id"]: t for t in trs}
    ch = []
    for tid, p in TR_PATCH.items():
        t = byid[tid]
        before = (t["year"], t["yearBasis"])
        t.update(p)
        if before != (t["year"], t["yearBasis"]):
            ch.append({"id": tid, "title": t["title"], "from": {"year": before[0], "basis": before[1]},
                       "to": {"year": t["year"], "basis": t["yearBasis"]}})
    review["translationsChanged"] = ch


def main():
    years = jl("years.json")
    review = {"missingIds": []}
    n = apply_notes(years)
    js("years.json", years)
    works = jl("works.json")
    apply_works(works, review)
    js("works.json", works)
    trs = jl("translations.json")
    apply_tr(trs, review)
    js("translations.json", trs)
    review["notes"] = n
    review["flags"] = [{"year": e["year"], "display": x["display"], "text": x["text"][:40], "flag": x["flag"]}
                       for e in years for x in e["notes"] if x.get("src") == "蔡譜" and "flag" in x]
    review["stillEstimated"] = [{"id": w["id"], "title": w["title"], "year": w["year"]}
                                for w in works if w["yearBasis"] == "estimated"]
    review["typoFixes"] = ["稽康集→嵇康集", "拾來主義→拿來主義", "未有天子之前→未有天才之前", "語私→語絲", "簌息→籟息",
                          "說錫→說鈤", "會稽故事雜集→會稽郡故書雜集", "改變國→改變國民精神（缺字）", "哀聖→哀塵",
                          "中國地質論→中國地質略論", "城新書局→啟新書局", "章錫深→章錫琛", "鶴見佑輔→鶴見祐輔",
                          "教印→校印（疑）", "儗播布→擬播布", "篡輯→纂輯", "重複句號「。。」"]
    js("review/cai.json", review)
    print("notes", n, "worksChanged", len(review["worksChanged"]), "missing", review["missingIds"],
          "stillEstimated", len(review["stillEstimated"]), "flags", len(review["flags"]))


if __name__ == "__main__":
    main()
