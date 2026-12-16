import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import letter_links  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


class LetterLinksTest(unittest.TestCase):
    def test_fa_days(self):
        self.assertEqual(letter_links._fa_days("上午得廣平信二函，六日及八日發"), {6, 8})
        self.assertEqual(letter_links._fa_days("得廣平信，廿四日發"), {24})
        self.assertIsNone(letter_links._fa_days("得許廣平信"))

    def test_match_same_day(self):
        days = {"1926-09-20": "下午寄廣平信。"}
        c, conf, _ = letter_links.match(days, "魯迅", "1926-09-20")
        self.assertEqual((c[0]["date"], conf), ("1926-09-20", "high"))

    def test_other_fa_date_excluded(self):
        days = {"1926-09-14": "上午得廣平信二函，六日及八日發。"}
        c, conf, _ = letter_links.match(days, "許廣平", "1926-09-12")
        self.assertEqual(conf, "low")

    def test_bidirectional_in_built_pages(self):
        for p in letter_links.load_links():
            with open(os.path.join(ROOT, f"works/liangdishu/{p['work']}.html"), encoding="utf-8") as f:
                wh = f.read()
            self.assertIn(f'id="{p["anchor"]}"', wh)
            for d in [x["date"] for x in p["diary"]]:
                self.assertIn(f"diary/{d[:4]}/{d[5:]}.html", wh)
                with open(os.path.join(ROOT, f"diary/{d[:4]}/{d[5:]}.html"), encoding="utf-8") as f:
                    self.assertIn(f"{p['work']}.html#{p['anchor']}", f.read())


if __name__ == "__main__":
    unittest.main()
