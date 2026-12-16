"""虛閣網正文轉換：簡轉繁、保留魯迅原字（于、云、游、着）、標點改「」、去注號。"""
import re, json, os, html, sys
sys.path.insert(0, os.path.dirname(__file__))
import opencc
import xuges
S2T = opencc.OpenCC('s2t'); T2S = opencc.OpenCC('t2s')
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
CLOUD = ['白云','黑云','乌云','云彩','云雾','云霄','云端','云集','风云','浮云','云层','云母','云烟','彩云','云海','云石','云朵','云霞','云雨','云翳','云峰','云气','云影','青云','烟云','云山','云天','云梯','红云','阴云','暮云','云锦','云鬓','云鬟','云间','祥云','云车','云龙','云中','乱云','碧云','愁云','云母','云汉','腾云','云游','云枝','云林','湿云','溼云','层云','云南','云水','云合','云门','云更','云长','云州','云岩','宝云','次云','吴云','云驹','云骏','桃色的云']
REPL = [('懼幹忌', '懼干忌'), ('複評刻', '復評刻'), ('街頭髮議論', '街頭發議論'), ('隻要', '只要'), ('鍾兒', '鐘兒'), ('隻有', '只有'), ('隻好', '只好'), ('髮表', '發表'), ('沉鍾', '沉鐘'), ('徵鳥', '征鳥'), ('徵服', '征服'), ('章武后往來', '章武後往來'), ('髮屋', '發屋'), ('張生髮其書', '張生發其書'), ('見意麪', '見意面'), ('淚始幹', '淚始乾'), ('複視', '復視'), ('複本形', '復本形'), ('無複', '無復'), ('離而複合', '離而復合'), ('數鬥', '數斗'), ('大如鬥', '大如斗'), ('鬥形', '斗形'), ('暗云覆水', '暗雲覆水')]
_Y_PRE = set('〇一二三四五六七八九十百千萬万两兩數数多有尚其剩無无之不而所年歲岁里丈月斤寸尺茶史')
_Y_NEXT = set('年卷人部種种里日月載载首篇章回力地暇波音味額额款孽黨党燼烬興兴悸韻韵生事资论')
def _yu_more(s, i):
    return (i > 0 and s[i-1] in _Y_PRE) or (i + 1 < len(s) and s[i+1] in _Y_NEXT)
def _fan_more(s, i):
    return (i > 0 and s[i-1] in '规模师典示防就楷标宏弘') or (i + 1 < len(s) and s[i+1] in '围式本畴例')
def conv(s):
    """簡體→繁體。于、云（言）、余（我）、范（姓）保持原字；云＋雲詞組轉為「雲」。"""
    P_YU, P_CLOUD, P_YUN, P_YU1, P_YU2, P_FAN1, P_FAN2 = ['\ue000', '\ue001', '\ue002', '\ue004', '\ue005', '\ue006', '\ue007']
    s = s.replace('着', '\ue008').replace('著', '\ue009')  # 魯迅用字：着、著不同，不轉
    s = s.replace('于', P_YU)
    for w in sorted(set(CLOUD), key=len, reverse=True):
        s = s.replace(w, w.replace('云', P_CLOUD))
    s = s.replace('云', P_YUN)
    s = re.sub('余', lambda m: P_YU1 if _yu_more(s, m.start()) else P_YU2, s)
    s = re.sub('范', lambda m: P_FAN1 if _fan_more(s, m.start()) else P_FAN2, s)
    s = S2T.convert(s)
    s = s.replace('\ue008', '着').replace('\ue009', '著')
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
    return '\n'.join('<p>' + html.escape(p, quote=False).replace('\n', '<br>') + '</p>' for p in paras)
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

# ---------- 日期 ----------
_D = {'〇': 0, '○': 0, '零': 0, 'O': 0, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}
def zhnum(s):
    s = s.strip()
    if re.fullmatch(r'\d+', s): return int(s)
    if '十' in s:
        a, b = s.split('十', 1)
        return (_D.get(a, 1) if a else 1) * 10 + (_D.get(b, 0) if b else 0)
    if s and all(c in _D for c in s): return int(''.join(str(_D[c]) for c in s))
    return None
_NUM = r'[〇○零一二三四五六七八九十\d]'
def dates_in(s):
    """依出現順序抽出 (年, 月|None, 日|None)。支援「一九二九年八月三十日」「1929年8月3日」「一千九百二十五年」。"""
    out = []
    for m in re.finditer(r'(%s{4})年(?:(%s{1,3})月)?(?:(%s{1,3})[日號号])?' % (_NUM, _NUM, _NUM), s):
        y = zhnum(m.group(1)); mo = zhnum(m.group(2)) if m.group(2) else None; d = zhnum(m.group(3)) if m.group(3) else None
        if y and 1881 <= y <= 1936: out.append((y, mo if mo and mo <= 12 else None, d if d and d <= 31 else None))
    for m in re.finditer(r'一千九百(二十|三十)([一二三四五六七八九]?)年(?:(%s{1,3})月)?(?:(%s{1,3})[日號号])?' % (_NUM, _NUM), s):
        y = 1900 + (20 if m.group(1) == '二十' else 30) + (_D[m.group(2)] if m.group(2) else 0)
        mo = zhnum(m.group(3)) if m.group(3) else None; d = zhnum(m.group(4)) if m.group(4) else None
        out.append((y, mo if mo and mo <= 12 else None, d if d and d <= 31 else None))
    return out
def fmt(t):
    y, mo, d = t
    return f'{y:04d}' + (f'-{mo:02d}' if mo else '') + (f'-{d:02d}' if mo and d else '')
def last_date(paras_trad):
    """最後幾段（署名行）中最後出現的日期"""
    for p in reversed(paras_trad[-3:]):
        ds = dates_in(p)
        if ds: return ds[-1]
    return None
def pub_info(notes):
    """注釋「最初發表于……」→ ((年,月,日), 刊物字串)"""
    n = re.sub(r'<[^>]+>', '', notes)
    m = re.search(r'最初[^。]{0,40}?发表于([^。；]{0,70})', n)
    if m:
        seg = conv(m.group(1))
        ds = dates_in(seg)
        v = re.search(r'《[^》]+》[^，。（]{0,12}', seg)
        if ds: return ds[0], (v.group(0) if v else '')
    return None, ''
def pub_date(notes): return pub_info(notes)[0]
