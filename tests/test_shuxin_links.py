import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import shuxin_links as sl  # noqa: E402


class T(unittest.TestCase):
    def test_serial(self):
        self.assertEqual(sl.serial_value("廿五"), 25)
        self.assertEqual(sl.serial_value("三十三"), 33)
        self.assertEqual(sl.serial_value("五八"), 58)
        self.assertEqual(sl.serial_value("九十三"), 93)
        self.assertEqual(sl.serial_value("一〇一"), 101)
        self.assertEqual(sl.serial_value("十"), 10)

    def test_match(self):
        self.assertTrue(sl.sentence_matches("午後寄季巿信", "許壽裳"))
        self.assertTrue(sl.sentence_matches("午後得胡適之信，即復", "胡適"))
        self.assertTrue(sl.sentence_matches("上午寄二弟信（九）", "周作人"))
        self.assertFalse(sl.sentence_matches("午代二弟寄宮竹心信", "周作人"))
        self.assertTrue(sl.sentence_matches("下午復徐懋庸信", "徐懋庸"))
        self.assertFalse(sl.sentence_matches("得二弟信", "周作人"))
        self.assertFalse(sl.sentence_matches("上午得靜農及霽野信，十七日發，下午又得霽野信，十四日發", "李霽野"))

    def test_links_valid(self):
        for e in sl.load_links():
            self.assertTrue(e["diary"])
            self.assertLessEqual(e["diary"][0]["date"], sl.shift(e["date"], 2))


if __name__ == "__main__":
    unittest.main()
