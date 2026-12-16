"""魯迅圖書館（luxunlib.com）日記單則頁編號：1932-01-01 = 10757，
每個有條目的日子佔一號、依序加 1；無條目日期不佔號。只算連結，不抓取該站內容。"""
import datetime as dt

BASE = "https://luxunlib.com/documents/"
START = dt.date(1932, 1, 1)
START_NO = 10757
END = dt.date(1936, 10, 18)
NO_ENTRY = {dt.date(1932, 1, 31)} | {dt.date(1936, 6, d) for d in range(6, 31)}


def entries():
    """依序回傳 [(date, number, note)]；note 目前一律為空（個別日期是否「失記」無從得知，以該站為準）。"""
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
