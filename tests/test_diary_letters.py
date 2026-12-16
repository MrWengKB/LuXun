import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import diary_letters as D  # noqa: E402


def landed(sent, lu=True, names=()):
    sp = D._phrase(sent, lu, names)
    return sent[sp[0]:sp[1]] if sp else None


class PhraseTest(unittest.TestCase):
    def test_reply_after_receipt_links_on_reply_word(self):
        self.assertEqual(landed("得許季巿信，廿三日發，午後復之"), "復之")
        self.assertEqual(landed("得錢玄同信，晚復"), "復")
        self.assertEqual(landed("得兼士信，十日發，即復之"), "復之")

    def test_sent_letter_links_on_xin(self):
        self.assertEqual(landed("寄矛塵信"), "信")
        self.assertEqual(landed("下午復西諦信"), "信")

    def test_receipt_xin_never_linked_for_lu_letters(self):
        self.assertEqual(landed("得曹聚仁寄蕭軍信，即轉寄"), "轉寄")
        self.assertNotEqual(landed("得二弟復信，即寄母親信", names=["母親"]), None)

    def test_recipient_alias_preferred(self):
        s = "寄二弟信，復三弟信"
        i = s.index("三弟信") + 3
        self.assertEqual(D._phrase(s, True, ["三弟"]), (i - 1, i))

    def test_received_letters_link_on_xin(self):
        self.assertEqual(landed("夜得廣平信，十四日發", lu=False), "信")


if __name__ == "__main__":
    unittest.main()
