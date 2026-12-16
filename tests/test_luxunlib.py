import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import luxunlib  # noqa: E402


class LuxunlibTest(unittest.TestCase):
    def setUp(self):
        self.no = {d: n for d, n, _ in luxunlib.entries()}

    def test_checked_points(self):
        for (y, m, d), n in {(1932, 1, 1): 10757, (1932, 1, 30): 10786, (1932, 2, 1): 10787,
                             (1933, 1, 1): 11122, (1934, 1, 1): 11487, (1935, 1, 1): 11852,
                             (1936, 1, 1): 12217, (1936, 6, 5): 12373, (1936, 7, 1): 12374}.items():
            self.assertEqual(self.no[dt.date(y, m, d)], n, (y, m, d))

    def test_skipped(self):
        self.assertNotIn(dt.date(1932, 1, 31), self.no)
        for d in range(6, 31):
            self.assertNotIn(dt.date(1936, 6, d), self.no)
        self.assertIn(dt.date(1936, 10, 18), self.no)
        self.assertNotIn(dt.date(1936, 10, 19), self.no)

    def test_1913(self):
        y = luxunlib.year_1913()
        self.assertTrue(y[1][0]["url"].endswith("/4121/"))
        self.assertTrue(y[12][-1]["url"].endswith("/4485/"))
        self.assertEqual(sum(len(v) for v in y.values()), 365)

    def test_1916(self):
        g = luxunlib.y1916_gap()[4]
        self.assertEqual((g[0]["date"], g[-1]["date"]), ("1916-04-13", "1916-04-30"))
        self.assertTrue(g[0]["url"].endswith("/5319/"))
        self.assertTrue(g[-1]["url"].endswith("/5336/"))

    def test_1922(self):
        y = luxunlib.y1922()
        self.assertEqual(sum(len(v) for v in y.values()), 29)
        self.assertNotIn(6, y)
        self.assertTrue(y[1][0]["url"].endswith("/8884/"))
        self.assertTrue(y[8][-1]["url"].endswith("/8903/"))
        self.assertTrue(y[9][-1]["url"].endswith("/8912/"))


if __name__ == "__main__":
    unittest.main()
