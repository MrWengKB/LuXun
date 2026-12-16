"""虛閣網正文轉換：簡轉繁、保留魯迅原字（于、云、游、着）、標點改「」、去注號。"""
import re, json, os, html, sys
sys.path.insert(0, os.path.dirname(__file__))
import opencc
import xuges
S2T = opencc.OpenCC('s2t'); T2S = opencc.OpenCC('t2s')
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
CLOUD = ['白云','黑云','乌云','云彩','云雾','云霄','云端','云集','风云','浮云','云层','云母','云烟','彩云','云海','云石','云朵','云霞','云雨','云翳','云峰','云气','云影','青云','烟云','云山','云天','云梯','红云','阴云','暮云','云锦','云鬓','云鬟','云间','祥云','云车','云龙','云中','乱云','碧云','愁云','云母','云汉','腾云','云游','云枝','云林','湿云','溼云','层云','云南','云水','云合','云门','云更','云长','云州','云岩','宝云','次云','吴云','云驹','云骏']
REPL = [('懼幹忌', '懼干忌'), ('複評刻', '復評刻')]
_Y_PRE = set('〇一二三四五六七八九十百千萬万两兩數数多有尚其剩無无之不而所年歲岁里丈月斤寸尺茶史')
_Y_NEXT = set('年卷人部種种里日月載载首篇章回力地暇波音味額额款孽黨党燼烬興兴悸韻韵生事资论')
def _yu_more(s, i):
    return (i > 0 and s[i-1] in _Y_PRE) or (i + 1 < len(s) and s[i+1] in _Y_NEXT)
def _fan_more(s, i):
    return (i > 0 and s[i-1] in '规模师典示防就楷标宏弘') or (i + 1 < len(s) and s[i+1] in '围式本畴例')
def conv(s):
    """簡體→繁體。于、云（言）、余（我）、范（姓）保持原字；云＋雲詞組轉為「雲」。"""
    P_YU, P_CLOUD, P_YUN, P_YU1, P_YU2, P_FAN1, P_FAN2 = ['\ue000', '\ue001', '\ue002', '\ue004', '\ue005', '\ue006', '\ue007']
    s = s.replace('于', P_YU)
    for w in sorted(set(CLOUD), key=len, reverse=True):
        s = s.replace(w, w.replace('云', P_CLOUD))
    s = s.replace('云', P_YUN)
    s = re.sub('余', lambda m: P_YU1 if _yu_more(s, m.start()) else P_YU2, s)
    s = re.sub('范', lambda m: P_FAN1 if _fan_more(s, m.start()) else P_FAN2, s)
    s = S2T.convert(s)
    s = (s.replace(P_YU, '于').replace(P_CLOUD, '雲').replace(P_YUN, '云')
          .replace(P_YU1, '餘').replace(P_YU2, '余').replace(P_FAN1, '範').replace(P_FAN2, '范'))
    for a_, b_ in REPL: s = s.replace(a_, b_)
    s = s.replace('“', '「').replace('”', '」').replace('‘', '『').replace('’', '』')
    s = s.replace('﹙', '（').replace('﹚', '）')
    s = re.sub(r'〔\d+〕', '', s)
    s = re.sub(r'[①-⑳㉑-㉟]', '', s)
    return s
def norm(t):
    t = T2S.convert(t)
    return re.sub(r'[\s\W_（）()\[\]「」『』“”‘’《》〈〉·．.,，。:：;；!！?？—\-－　﹙﹚]', '', t)
def para_html(paras):
    return '\n'.join('<p>' + html.escape(p, quote=False) + '</p>' for p in paras)
def fetch_item(sec, files):
    """合併多頁。回傳 (簡體標題, 簡體段落, 注釋文字)"""
    allp, alln, title = [], '', None
    for f in files:
        t, ps, hn, n = xuges.page(f'{sec}/{f}')
        if title is None: title = t
        allp += ps; alln += n
    return title, allp, alln
def ours_text(coll, wid):
    p = f'{R}/data/texts/{coll}/{wid}.html'
    t = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
    t = re.sub(r'<p class="draft-note">.*?</p>', '', t, flags=re.S)
    t = re.sub(r'<span class="pgno">.*?</span>', '', t)
    return re.sub(r'<[^>]+>', '', t)
def plain(s): return re.sub(r'\s+', '', T2S.convert(re.sub(r'<[^>]+>', '', s)))
def containment(a, b, n=6):
    """a 的 n-gram 中有多少比例出現在 b"""
    A, B = norm(a), norm(b)
    if len(A) < n: return 1.0 if A in B else 0.0
    g = {A[i:i+n] for i in range(len(A)-n+1)}
    Bg = {B[i:i+n] for i in range(len(B)-n+1)}
    return len(g & Bg) / len(g)

# ---------- 資料寫入 ----------
SRC_NAME = '虛閣網（1981 年版正文）'
def src(sec, f, note=''):
    n = '已刪去注釋與編者按語，僅取正文；簡體以 OpenCC s2t 轉為繁體並校核'
    if note: n += '；' + note
    return {'name': SRC_NAME, 'url': f'{xuges.BASE}{sec}/{f}', 'note': n}
class Data:
    def __init__(self):
        self.wp = f'{R}/data/works.json'
        self.works = json.load(open(self.wp, encoding='utf-8'))
        self.by = {w['id']: w for w in self.works}
    def save(self):
        json.dump(self.works, open(self.wp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    def newid(self, coll):
        n = max([int(w['id'].rsplit('-', 1)[1]) for w in self.works if w['collection'] == coll] + [0]) + 1
        return f'{coll}-{n:03d}'
    def write_text(self, w, body):
        d = f'{R}/data/texts/{w["collection"]}'; os.makedirs(d, exist_ok=True)
        open(f'{d}/{w["id"]}.html', 'w', encoding='utf-8').write(body.strip() + '\n')
    def add(self, rec, body):
        rec['id'] = self.newid(rec['collection'])
        self.works.append(rec); self.by[rec['id']] = rec
        self.write_text(rec, body)
        return rec['id']
    def reorder(self, coll, ids):
        """依 ids 順序重編 order（1 起）；集內未列者接在後面。"""
        rest = [w['id'] for w in sorted([w for w in self.works if w['collection'] == coll], key=lambda w: w.get('order', 0)) if w['id'] not in ids]
        for i, wid in enumerate(list(ids) + rest, 1): self.by[wid]['order'] = i
