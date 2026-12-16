import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import diary_links  # noqa: E402


class LinkifyTest(unittest.TestCase):
    def test_only_confirmed_titles_linked(self):
        m = {("1925-01-01", "吶喊"): "works/nahan/index.html"}
        h = str(diary_links.linkify("贈以《吶喊》，又《故鄉》一本。<b>", "1925-01-01", m))
        self.assertIn('<a class="title-ref" href="../works/nahan/index.html">《吶喊》</a>', h)
        self.assertIn("《故鄉》", h)
        self.assertNotIn('">《故鄉》', h)
        self.assertIn("&lt;b&gt;", h)

    def test_no_untitled_notes(self):
        self.assertEqual(str(diary_links.linkify("夜成短文一篇。", "1925-01-01", {})), "夜成短文一篇。")

    def test_defaults(self):
        c = {"type": "collection", "id": "x", "title": "吶喊", "url": "u"}
        self.assertEqual(diary_links.default_status("吶喊", [c], 1923), "auto")
        w = {"type": "work", "id": "w", "title": "故鄉", "url": "u", "year": 1921, "kind": "小說"}
        self.assertEqual(diary_links.default_status("故鄉", [w], 1925), "pending")


if __name__ == "__main__":
    unittest.main()
