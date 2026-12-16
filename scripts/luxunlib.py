"""魯迅圖書館（luxunlib.com）日記單則頁編號：1932-01-01 = 10757，
每個有條目的日子佔一號、依序加 1；無條目日期不佔號。只算連結，不抓取該站內容。"""
import datetime as dt

BASE = "https://luxunlib.com/documents/"
START = dt.date(1932, 1, 1)
START_NO = 10757
END = dt.date(1936, 10, 18)
NO_ENTRY = {dt.date(1932, 1, 31)} | {dt.date(1936, 6, d) for d in range(6, 31)}


def entries():
    """依序回傳 [(date, number, note)]；note 目前一律為空。"""
    out, n, d = [], START_NO, START
    while d <= END:
        if d not in NO_ENTRY:
            out.append((d, n, ""))
            n += 1
        d += dt.timedelta(1)
    return out


def by_year():
    res = {}
    for d, n, note in entries():
        res.setdefault(d.year, {}).setdefault(d.month, []).append(
            {"day": d.day, "date": d.isoformat(), "url": f"{BASE}{n}/", "note": note})
    return res


# 1913 年全年：1913-01-01 = 4121，12-31 = 4485（365 日，逐日加 1）
Y1913_START_NO = 4121


def year_1913():
    res, d = {}, dt.date(1913, 1, 1)
    while d.year == 1913:
        n = Y1913_START_NO + (d - dt.date(1913, 1, 1)).days
        res.setdefault(d.month, []).append(
            {"day": d.day, "date": d.isoformat(), "url": f"{BASE}{n}/", "note": ""})
        d += dt.timedelta(1)
    return res


# 1916-04-13 至 04-30 缺漏：04-13 = 5319，04-30 = 5336（18 日，逐日加 1）
def y1916_gap():
    out = []
    for i in range(18):
        d = dt.date(1916, 4, 13 + i)
        out.append({"day": d.day, "date": d.isoformat(), "url": f"{BASE}{5319 + i}/", "note": ""})
    return {4: out}


# 1922 年：魯迅圖書館僅存零星條目（許壽裳摘錄），編號不連續，逐筆核對（目前 1–8 月；6 月無）。
Y1922 = {(1, 14): 8884, (1, 27): 8885, (2, 1): 8886, (2, 2): 8887, (2, 16): 8888, (2, 17): 8889,
         (2, 26): 8890, (3, 6): 8891, (3, 17): 8892, (4, 30): 8893, (5, 22): 8894, (5, 25): 8895,
         (7, 3): 8896, (7, 16): 8897, (7, 28): 8898, (7, 31): 8899,
         (8, 7): 8900, (8, 10): 8901, (8, 27): 8902, (8, 29): 8903,
         # 9 月：編號依序接 8903（待核對 09-03 = 8904、09-30 = 8912）
         (9, 3): 8904, (9, 12): 8905, (9, 14): 8906, (9, 16): 8907, (9, 17): 8908,
         (9, 21): 8909, (9, 23): 8910, (9, 24): 8911, (9, 30): 8912}


def y1922():
    res = {}
    for (m, d), n in sorted(Y1922.items()):
        res.setdefault(m, []).append(
            {"day": d, "date": f"1922-{m:02d}-{d:02d}", "url": f"{BASE}{n}/", "note": ""})
    return res
