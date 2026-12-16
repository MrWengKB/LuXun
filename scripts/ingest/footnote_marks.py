"""日記底本（維基文庫）註腳標記的清理與殘留檢查。

底本註腳號碼多為「〔4〕」，但常有變體：「 4]」「〔2 〕」「[4]」，或括號錯位成「〔4…6〕」。
舊版只認「〔\\d+〕」，其餘變體被當成正文留下（如《炭畫》 4]事）。
"""
import re

MARK = '\u0001'

# 規則型變體：註腳號碼被括號包住（容許空白、半形／全形括號混用）
_WRAPPED = re.compile(r'[〔\[［]\s*\d{1,3}\s*[〕\]］]')
# 規則型變體：NoteTag 之後只剩「 4]」「 5〕」（左括號丟失）
_RIGHT_ONLY = re.compile(r'\s+\d{1,3}\s*[\]〕］](?=\S)')


def to_marks(s):
    """把各種註腳號碼變體換成 MARK（呼叫端之後會刪掉 MARK）。"""
    s = _WRAPPED.sub(MARK, s)
    return _RIGHT_ONLY.sub(MARK, s)


_OK_PAIR = re.compile(r'\[[^\[\]\d]*\]|［[^［］\d]*］|〔[^〔〕\d]*〕')


def leftovers(text):
    """回傳可疑的註腳殘留片段：含數字的括號段，或配不成對的括號。
    合法的編者校注（「[胡]」「〔琉〕」「[？]」等不含數字且成對者）不算。"""
    rest = _OK_PAIR.sub('', text)
    return [rest[max(0, m.start() - 8):m.end() + 8]
            for m in re.finditer(r'[\[\]［］〔〕]', rest)]
