"""紀年、干支、虛歲與農曆換算工具。

農曆換算以 sxtwl（壽星天文曆）為主，lunardate 互校；兩者不一致時拋出例外。
"""
from __future__ import annotations

import datetime as _dt

import sxtwl
from lunardate import LunarDate

FIRST_YEAR, LAST_YEAR = 1881, 1936
BIRTH_YEAR = 1881

GAN = "甲乙丙丁戊己庚辛壬癸"
ZHI = "子丑寅卯辰巳午未申酉戌亥"
DIGITS = "〇一二三四五六七八九"
MONTHS = ["正", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二"]


def ganzhi(year: int) -> str:
    """公元年 → 干支（以農曆年為準，指該公元年大部分時間所屬的干支年）。"""
    i = (year - 4) % 60
    return GAN[i % 10] + ZHI[i % 12]


def cn_number(n: int) -> str:
    """1–99 → 漢字數字（一、十、十一、二十、二十五）。"""
    if not 0 < n < 100:
        raise ValueError(n)
    tens, ones = divmod(n, 10)
    s = ""
    if tens:
        s = ("" if tens == 1 else DIGITS[tens]) + "十"
    if ones:
        s += DIGITS[ones]
    return s


def cn_year_digits(year: int) -> str:
    """1918 → 一九一八"""
    return "".join(DIGITS[int(c)] for c in str(year))


def reign(year: int) -> dict:
    """公元年 → 朝代、年號、年號紀年。"""
    if not FIRST_YEAR <= year <= LAST_YEAR:
        raise ValueError(year)
    if year <= 1908:
        dynasty, name, n = "清", "光緒", year - 1874
    elif year <= 1911:
        dynasty, name, n = "清", "宣統", year - 1908
    else:
        dynasty, name, n = "中華民國", "民國", year - 1911
    ry = "元年" if n == 1 else cn_number(n) + "年"
    label = f"{name}{ry}" if dynasty == "清" else f"中華民國{ry}"
    return {"dynasty": dynasty, "reign": name, "reignYear": ry, "label": label}


def age(year: int) -> int:
    """虛歲（出生年為一歲）。"""
    return year - BIRTH_YEAR + 1


def age_label(year: int) -> str:
    return cn_number(age(year)) + "歲"


# ---------- 農曆 ----------

def lunar_day_name(d: int) -> str:
    if d <= 10:
        return "初" + ("十" if d == 10 else DIGITS[d])
    return cn_number(d) + "日"


def lunar_month_name(m: int, leap: bool = False) -> str:
    return ("閏" if leap else "") + MONTHS[m - 1] + "月"


def _sxtwl(y: int, m: int, d: int, leap: bool) -> _dt.date:
    day = sxtwl.fromLunar(y, m, d, leap)
    return _dt.date(day.getSolarYear(), day.getSolarMonth(), day.getSolarDay())


def _lunardate(y: int, m: int, d: int, leap: bool) -> _dt.date:
    return LunarDate(y, m, d, leap).toSolarDate()


def lunar_to_solar(y: int, m: int, d: int, leap: bool = False) -> _dt.date:
    """農曆 y 年 m 月 d 日 → 公曆日期。y 為該農曆年正月所在的公元年。"""
    a = _sxtwl(y, m, d, leap)
    try:
        b = _lunardate(y, m, d, leap)
    except ValueError:
        b = None
    if b is not None and a != b:
        raise ValueError(f"sxtwl/lunardate 不一致：{y}-{m}-{d} leap={leap}: {a} vs {b}")
    # sxtwl 對不存在的日期（如小月三十）會順延，需回查
    back = sxtwl.fromSolar(a.year, a.month, a.day)
    if (back.getLunarMonth(), back.getLunarDay(), bool(back.isLunarLeap())) != (m, d, leap):
        raise ValueError(f"農曆日期不存在：{y}年{lunar_month_name(m, leap)}{d}日")
    return a


def lunar_month_length(y: int, m: int, leap: bool = False) -> int:
    try:
        lunar_to_solar(y, m, 30, leap)
        return 30
    except ValueError:
        return 29


def lunar_month_range(y: int, m: int, leap: bool = False) -> tuple[_dt.date, _dt.date]:
    return lunar_to_solar(y, m, 1, leap), lunar_to_solar(y, m, lunar_month_length(y, m, leap), leap)


def leap_month(y: int) -> int:
    """該農曆年的閏月（無則 0）。"""
    for m in range(1, 13):
        try:
            lunar_to_solar(y, m, 1, True)
            return m
        except ValueError:
            continue
    return 0


def format_lunar_date(y: int, m: int, d: int | None = None, leap: bool = False) -> str:
    """依 §10.5 顯示：公曆在前，農曆加括號。"""
    lm = lunar_month_name(m, leap)
    if d is not None:
        s = lunar_to_solar(y, m, d, leap)
        dn = lunar_day_name(d)
        return f"{s.year}年{s.month}月{s.day}日（農曆{lm}{dn}）"
    a, b = lunar_month_range(y, m, leap)
    if (a.year, a.month) == (b.year, b.month):
        sol = f"{a.year}年{a.month}月"
    elif a.year == b.year:
        sol = f"{a.year}年{a.month}–{b.month}月"
    else:
        sol = f"{a.year}年{a.month}月–{b.year}年{b.month}月"
    return f"{sol}（農曆{lm}）"


def solar_iso(y: int, m: int, d: int | None = None, leap: bool = False) -> dict:
    """回傳資料用結構：{"solar", "lunarMonth", "lunarDay", "leap", "precision"}。"""
    if d is not None:
        s = lunar_to_solar(y, m, d, leap)
        return {"solar": s.isoformat(), "precision": "day", "display": format_lunar_date(y, m, d, leap)}
    a, b = lunar_month_range(y, m, leap)
    return {"solar": a.isoformat(), "solarEnd": b.isoformat(), "precision": "month",
            "display": format_lunar_date(y, m, None, leap)}
