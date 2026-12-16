import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import peoplelib as pl


class PeopleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.people = pl.load_people()
        cls.m = pl.Matcher(cls.people)
        cls.by = {p["name"]: p["id"] for p in cls.people}

    def match(self, date, text):
        return [(a, pid) for s, e, a, pid in self.m.finditer(date, text)]

    def test_ids_unique(self):
        ids = [p["id"] for p in self.people]
        self.assertEqual(len(ids), len(set(ids)))

    def test_longest_alias_wins(self):
        r = self.match("1914-03-01", "得二弟婦信，二弟來")
        self.assertEqual(r[0][1], self.by["羽太信子"])
        self.assertEqual(r[1][1], self.by["周作人"])

    def test_jingsong_edition_not_person(self):
        self.assertEqual(self.match("1913-06-22", "購景宋本《李翰林集》"), [("景宋", None)])
        self.assertEqual(self.match("1930-01-01", "景宋來")[0][1], self.by["許廣平"])

    def test_sandi_fu_by_date(self):
        self.assertEqual(self.match("1915-01-01", "三弟婦信")[0][1], self.by["羽太芳子"])
        self.assertEqual(self.match("1930-01-01", "三弟婦信")[0][1], self.by["王蘊如"])

    def test_kin_scope(self):
        self.assertEqual({p["name"] for p in self.people if p["cat"] == "kin"},
                         {"朱安", "許廣平", "周海嬰", "周作人", "周建人", "周伯宜", "魯瑞", "王蘊如", "羽太信子", "羽太芳子"})

    def test_link_names(self):
        h = pl.link_names("午後有麟來。購《伏園集》一本。", "1925-01-04", self.m, {self.by["荊有麟"], self.by["孫伏園"]})
        self.assertIn('href="../people/jing-you-lin.html">有麟</a>', h)
        self.assertNotIn("people/sun-fu-yuan", h)  # 書名內不連

    def test_nolink_not_linked(self):
        h = pl.link_names("協和來", "1930-01-01", self.m, {self.by["張協和"]})
        self.assertNotIn("<a", h)


if __name__ == "__main__":
    unittest.main()
