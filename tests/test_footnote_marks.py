import glob
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts", "ingest"))
import footnote_marks as F  # noqa: E402


def clean(s):
    return F.to_marks(s).replace(F.MARK, "")


class MarksTest(unittest.TestCase):
    def test_variants(self):
        self.assertEqual(clean("所譯《炭畫》 4]事與"), "所譯《炭畫》事與")
        self.assertEqual(clean("保應試知事 5]者"), "保應試知事者")
        self.assertEqual(clean("證書〔2 〕一枚"), "證書一枚")
        self.assertEqual(clean("信〔4〕一分"), "信一分")
        self.assertEqual(clean("信[4]一分"), "信一分")

    def test_editor_marks_untouched(self):
        for s in ("吳[胡]君", "琉〔璃〕廠", "花［火］神廟", "午午[？]寄", "信（15）並"):
            self.assertEqual(clean(s), s)

    def test_leftovers(self):
        self.assertTrue(F.leftovers("夏〔4萊蒂來取譯稿〕"))
        self.assertTrue(F.leftovers("稿6〕。"))
        self.assertEqual(F.leftovers("吳[胡]君、琉〔璃〕廠、花［火］"), [])


class DiaryDataTest(unittest.TestCase):
    def test_no_footnote_residue_in_diary(self):
        bad = []
        for f in sorted(glob.glob(os.path.join(ROOT, "data", "diary", "*.json"))):
            for d in json.load(open(f, encoding="utf8"))["days"]:
                for k in ("weather", "text"):
                    if F.leftovers(d.get(k) or ""):
                        bad.append((d["date"], k))
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
