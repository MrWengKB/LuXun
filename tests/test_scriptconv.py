import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import scriptconv  # noqa: E402


class ScriptConvTest(unittest.TestCase):
    def test_names_and_titles(self):
        self.assertEqual(scriptconv.t2s("魯迅《吶喊》《準風月談》"), "鲁迅《呐喊》《准风月谈》")

    def test_one_to_many_by_phrase(self):
        self.assertEqual(scriptconv.t2s("頭髮 發現 皇后 後來 乾隆 幹部"), "头发 发现 皇后 后来 乾隆 干部")

    def test_ids_links_scripts_untouched(self):
        h = ('<html lang="zh-Hant"><a id="d-1925-03-11" href="../diary/1925.html#d-1925-03-11">魯迅</a>'
             '<img src="assets/a.png" srcset="assets/a.png 1x, assets/b.png 2x" alt="魯迅"><script>var x="魯";</script>')
        s = scriptconv.to_simplified_page(h)
        self.assertIn('lang="zh-Hans"', s)
        self.assertIn('id="d-1925-03-11" href="../diary/1925.html#d-1925-03-11">鲁迅<', s)  # 頁面連結與錨點不變
        self.assertIn('src="../assets/a.png" srcset="../assets/a.png 1x, ../assets/b.png 2x" alt="鲁迅"', s)
        self.assertIn('var x="魯";', s)  # script 內不轉
        self.assertNotIn("魯迅</a>", s)

    def test_zhe_zhuo_independent(self):
        self.assertEqual(scriptconv.t2s("看著他，著作，睡着了，着手"), "看著他，著作，睡着了，着手")
        t2s, r = scriptconv.fold_table(set("着著"))
        self.assertNotIn("着", r)
        self.assertNotIn("著", r)
        self.assertNotIn("着", t2s)
        self.assertNotIn("著", t2s)

    def test_fold_table(self):
        t2s, r = scriptconv.fold_table(set("后後發髮发里裏"))
        self.assertEqual(t2s["發"], "发")
        self.assertEqual(r["发"][0], "发")
        self.assertTrue(set("發髮") <= set(r["发"]))
        self.assertEqual(set(r["為"]), set("為爲"))  # 異體互通
        self.assertEqual(set(r.get("發", "發")), set("發"))  # 繁體字不反向擴展到簡體以外的字
        self.assertTrue(set("後") <= set(r["后"]))


if __name__ == "__main__":
    unittest.main()
