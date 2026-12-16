import glob
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import shuzhang as sz  # noqa: E402

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "shuzhang", "raw")


def chars(s):
    return sorted(c for c in s if not c.isspace())


class T(unittest.TestCase):
    def test_lossless(self):
        """各欄相加與原文逐字相同（只切欄、不改字、不丟字）。"""
        for p in sorted(glob.glob(os.path.join(RAW, "*.txt"))):
            y = int(os.path.basename(p)[:4])
            with open(p, encoding="utf-8") as f:
                raw = f.read()
            body = [l for l in raw.split("\n") if l.strip() and l.strip() != "---" and not l.strip().endswith("年书帐及附录") and l.strip() != "鲁迅"]
            out, _ = sz.parse(raw, y)
            got = []
            for b in out["blocks"]:
                if b["t"] == "item":
                    got.append(b["name"] + b["price"] + b["date"] + b["note"])
                else:
                    got.append(b["text"])
            self.assertEqual(chars("".join(body)), chars("".join(got)), f"{y} 年切欄後字數不符")

    def test_price_dec(self):
        r = sz.parse_item("观无量寿佛经图赞一册 〇·三一二")
        self.assertEqual(r["price"], "〇·三一二")
        r = sz.parse_item("随轩金石文字四册 二·四○二五·○六三")
        self.assertEqual((r["price"], r["subtotal"]), ("二·四○", "二五·○六三"))
        r = sz.parse_item("学芸論钞一本 一·八五○五七·一五○")
        self.assertEqual((r["price"], r["subtotal"]), ("一·八五○", "五七·一五○"))

    def test_price_glued_date(self):
        r = sz.parse_item("新俄文学之曙光期一本 ○·六○一月六日")
        self.assertEqual((r["price"], r["date"]), ("○·六○", "一月六日"))
        r = sz.parse_item("叛逆者一本 ○·六五○三月二十五日")
        self.assertEqual((r["price"], r["date"]), ("○·六五○", "三月二十五日"))
        r = sz.parse_item("百家唐诗选八本 二·四○一月二十三日六·六○○")
        self.assertEqual((r["price"], r["date"], r["subtotal"]), ("二·四○", "一月二十三日", "六·六○○"))

    def test_note_and_gift(self):
        r = sz.parse_item("龙门造象题记拓片二十三枚 胡绥之赠三月二十八日二二·二○○")
        self.assertEqual((r["name"], r["note"], r["date"], r["subtotal"]), ("龙门造象题记拓片二十三枚", "胡绥之赠", "三月二十八日", "二二·二○○"))

    def test_date_resolve(self):
        self.assertEqual(sz.resolve_date("六月二十三［二］日"), (6, 22, True))
        self.assertEqual(sz.resolve_date("七[六]月十日"), (6, 10, True))
        self.assertEqual(sz.resolve_date("九月三十［二十九］日"), (9, 29, True))
        self.assertEqual(sz.resolve_date("十乙月二日"), (11, 2, False))
        self.assertEqual(sz.resolve_date("〔十二月二十七日〕"), (12, 27, False))
        self.assertEqual(sz.resolve_date("正月二日"), (1, 2, False))
        self.assertEqual(sz.resolve_date("十二月卅一日"), (12, 31, False))

    def test_inherit(self):
        out, _ = sz.parse("1912年书帐及附录\n鲁迅\n壬子北行以后书帐\n齐物论释一册 〇·三〇 四月二十八日\n鬼灶拓本一枚 〇·八〇\n", 1912)
        items = [b for b in out["blocks"] if b["t"] == "item"]
        self.assertEqual([b["md"] for b in items], ["04-28", "04-28"])
        self.assertEqual(items[1]["date"], "")

    def test_all_dates_resolved(self):
        for p in sorted(glob.glob(os.path.join(RAW, "*.txt"))):
            y = int(os.path.basename(p)[:4])
            with open(p, encoding="utf-8") as f:
                out, rev = sz.parse(f.read(), y)
            for b in out["blocks"]:
                if b["t"] == "item":
                    self.assertTrue(b["md"], f"{y} {b['name']} 無日期")

    def test_traditional(self):
        self.assertEqual(sz.to_trad("于越先贤"), "于越先賢")
        self.assertEqual(sz.to_trad("范云台"), "范雲臺")


if __name__ == "__main__":
    unittest.main()
