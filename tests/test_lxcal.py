import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import lxcal  # noqa: E402


class GanzhiTest(unittest.TestCase):
    def test_endpoints(self):
        self.assertEqual(lxcal.ganzhi(1881), "辛巳")
        self.assertEqual(lxcal.ganzhi(1936), "丙子")

    def test_known_years(self):
        known = {1894: "甲午", 1898: "戊戌", 1900: "庚子", 1911: "辛亥", 1912: "壬子",
                 1918: "戊午", 1919: "己未", 1924: "甲子", 1927: "丁卯", 1931: "辛未"}
        for y, gz in known.items():
            self.assertEqual(lxcal.ganzhi(y), gz, y)

    def test_cycle(self):
        for y in range(1881, 1937):
            self.assertEqual(lxcal.ganzhi(y), lxcal.ganzhi(y + 60))
        self.assertEqual(len({lxcal.ganzhi(y) for y in range(1881, 1941)}), 60)


class ReignTest(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(lxcal.reign(1881)["label"], "光緒七年")
        self.assertEqual(lxcal.reign(1908)["label"], "光緒三十四年")
        self.assertEqual(lxcal.reign(1909)["label"], "宣統元年")
        self.assertEqual(lxcal.reign(1911)["label"], "宣統三年")
        self.assertEqual(lxcal.reign(1912)["label"], "中華民國元年")
        self.assertEqual(lxcal.reign(1918)["label"], "中華民國七年")
        self.assertEqual(lxcal.reign(1936)["label"], "中華民國二十五年")

    def test_out_of_range(self):
        with self.assertRaises(ValueError):
            lxcal.reign(1880)
        with self.assertRaises(ValueError):
            lxcal.reign(1937)

    def test_age(self):
        self.assertEqual(lxcal.age(1881), 1)
        self.assertEqual(lxcal.age(1918), 38)
        self.assertEqual(lxcal.age_label(1918), "三十八歲")
        self.assertEqual(lxcal.age_label(1936), "五十六歲")

    def test_cn_number(self):
        self.assertEqual([lxcal.cn_number(n) for n in (1, 10, 11, 20, 25, 34)],
                         ["一", "十", "十一", "二十", "二十五", "三十四"])
        self.assertEqual(lxcal.cn_year_digits(1925), "一九二五")


class LunarTest(unittest.TestCase):
    def test_birthday(self):
        # 光緒七年八月初三 = 1881-09-25
        self.assertEqual(lxcal.lunar_to_solar(1881, 8, 3), dt.date(1881, 9, 25))
        self.assertEqual(lxcal.format_lunar_date(1881, 8, 3), "1881年9月25日（農曆八月初三）")

    def test_death_day(self):
        # 1936-10-19 = 丙子年九月初五
        self.assertEqual(lxcal.lunar_to_solar(1936, 9, 5), dt.date(1936, 10, 19))

    def test_new_years(self):
        self.assertEqual(lxcal.lunar_to_solar(1912, 1, 1), dt.date(1912, 2, 18))
        self.assertEqual(lxcal.lunar_to_solar(1918, 1, 1), dt.date(1918, 2, 11))

    def test_twelfth_month_crosses_year(self):
        d = lxcal.lunar_to_solar(1887, 12, 20)
        self.assertEqual(d.year, 1888)

    def test_month_range_display(self):
        self.assertEqual(lxcal.format_lunar_date(1892, 2), "1892年2–3月（農曆二月）")
        self.assertEqual(lxcal.format_lunar_date(1893, 12), "1894年1–2月（農曆十二月）")

    def test_leap(self):
        self.assertEqual(lxcal.leap_month(1884), 5)
        self.assertIn("閏五月", lxcal.format_lunar_date(1884, 5, leap=True))
        with self.assertRaises(ValueError):
            lxcal.lunar_to_solar(1885, 5, 1, True)

    def test_invalid_day(self):
        lengths = {lxcal.lunar_month_length(1900, m) for m in range(1, 13)}
        self.assertEqual(lengths, {29, 30})

    def test_day_names(self):
        self.assertEqual(lxcal.lunar_day_name(3), "初三")
        self.assertEqual(lxcal.lunar_day_name(10), "初十")
        self.assertEqual(lxcal.lunar_day_name(16), "十六日")
        self.assertEqual(lxcal.lunar_day_name(21), "二十一日")


if __name__ == "__main__":
    unittest.main()
