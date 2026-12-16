import re,json,os,sys,collections
import ws,toc,extract
from bs4 import BeautifulSoup
OUT='/home/user/luxun'
# id, wiki title, vol, kind, default year(edit/published), group-able
C=[
 ('nahan','吶喊',1,'小說',1923),('fen','墳',1,'雜文',1926),('yecao','野艸',1,'散文詩',1927),
 ('refeng','熱風',2,'雜文',1925),('panghuang','彷徨',2,'小說',1926),('zhaohua','朝花夕拾',2,'散文',1928),('gushixinbian','故事新編',2,'小說',1936),
 ('huagai','華蓋集',3,'雜文',1926),('huagaixu','華蓋集續編',3,'雜文',1927),('eryi','而已集',3,'雜文',1928),
 ('sanxian','三閒集',4,'雜文',1932),('erxin','二心集',4,'雜文',1932),('weiziyou','偽自由書',4,'雜文',1933),
 ('nanqiang','南腔北調集',5,'雜文',1934),('zhunfengyue','准風月談',5,'雜文',1934),('bianwen','花邊文學',5,'雜文',1936),
 ('qiejieting','且介亭雜文',6,'雜文',1937),('qiejieting2','且介亭雜文二集',6,'雜文',1937),('qiejietingmo','且介亭雜文末編',6,'雜文',1937),
 ('liangdishu','兩地書',7,'書信',1933),('jiwaiji','集外集',7,'雜文',1935),('jiwaijishiyi','集外集拾遺',7,'雜文',1938),
 ('kuaiji','會稽郡故書雜集',8,'輯校',1915),('guxiaoshuo','古小說鉤沈',8,'輯校',1938),
 ('jikang','嵇康集',9,'輯校',1938),('xiaoshuoshilue','中國小說史略',9,'學術',1925),
 ('xiaoshuojiuwen','小說舊聞鈔',10,'學術',1926),('tangsong','唐宋傳奇集',10,'輯校',1927),('hanwenxue','漢文學史綱要',10,'學術',1938),
 ('buyi-jiwai','集外集拾遺補編',None,'雜文',1952),('buyi-guji','古籍序跋集',None,'序跋',1938),('buyi-yiwen','譯文序跋集',None,'序跋',1938),('buyi-shi','魯迅詩集',None,'詩',1938),('buyi-qita','其他補遺',None,'雜文',1938)]
WIKI={'yecao':'野艸','huagaixu':['華蓋集續編','華蓋集續編補編'],'qiejietingmo':['且介亭雜文末編','且介亭雜文附集'],
 'buyi-qita':[]}
ZH='〇一二三四五六七八九'
def zhnum(s):
    s=s.replace('○','〇').replace('Ｏ','〇').replace('零','〇')
    if all(c in ZH for c in s): return int(''.join(str(ZH.index(c)) for c in s))
    if s=='十':return 10
    m=re.fullmatch(r'([一二三四五六七八九]?)十([一二三四五六七八九]?)',s)
    if m: return (ZH.index(m.group(1)) if m.group(1) else 1)*10+(ZH.index(m.group(2)) if m.group(2) else 0)
    m=re.fullmatch(r'二十([一二三四五六七八九]?)',s)
    return None
NUMC=r'[〇○零一二三四五六七八九十]'
NUM=NUMC+'+'
def norm(t):
    t=extract.conv(t) if False else t
    t=re.sub(r'[\s_《》〈〉「」“”"\'（）()\[\]【】〔〕‘’]','',t)
    return t.replace('沉','沈').replace('鈎','鉤').replace('襍','雜')
def plain(html):
    return re.sub(r'<[^>]+>','',html.replace('</p>','\n').replace('<br>','\n'))
def sigdate(html,hyear=None):
    """從文末署名抽日期。回傳 (date 字串, 完整度) 或 None"""
    paras=[p.strip() for p in plain(html).split('\n') if p.strip()]
    cand=[p for p in paras[-4:] if len(p)<70 and re.match(r'^[\W\sA-Za-z（(〔]{0,10}(?:魯迅|L\.?S\.?|[\u4e00-\u9fff]{0,6})?[\W\s]{0,4}(?:\d{4}|[〇○零一二三四五六七八九十]{1,4}[年月])',p.replace(' ','').replace('\u3000',''))]
    best=None
    for p in reversed(cand):
        p2=p.replace(' ','').replace('　','')
        m=re.search(r'(\d{4})年(\d{1,2})月(\d{1,2})日',p2)
        if m: return f'{int(m.group(1)):04d}-{int(m.group(2)):02d}-{int(m.group(3)):02d}',p
        m=re.search(r'(%s{4})年(%s)月(%s)[日號]'%(NUMC,NUM,NUM),p2)
        if m:
            y,mo,d=zhnum(m.group(1)),zhnum(m.group(2)),zhnum(m.group(3))
            if y and mo and d and 1881<=y<=1936 and mo<=12 and d<=31: return f'{y:04d}-{mo:02d}-{d:02d}',p
        m=re.search(r'(%s{4})年(%s)月'%(NUMC,NUM),p2)
        if m and len(p2)<=24:
            y,mo=zhnum(m.group(1)),zhnum(m.group(2))
            if y and mo and 1881<=y<=1936 and mo<=12: return f'{y:04d}-{mo:02d}',p
        m=re.search(r'(%s{4})年'%NUMC,p2)
        if m and len(p2)<=20:
            y=zhnum(m.group(1))
            if y and 1881<=y<=1936: return f'{y:04d}',p
        m=re.search(r'^(%s)月(%s)[日號]'%(NUM,NUM),p2)
        if m and hyear:
            mo,d=zhnum(m.group(1)),zhnum(m.group(2))
            if mo and d and mo<=12 and d<=31: return f'{hyear:04d}-{mo:02d}-{d:02d}',p
    return None
def hdate_parse(h):
    if not h: return None
    m=re.match(r'(\d{3,4})年(?:(\d{1,2})月(?:(\d{1,2})日)?)?',h)
    if not m: return None
    y=int(m.group(1)); 
    return '-'.join([f'{y:04d}']+([f'{int(m.group(2)):02d}'] if m.group(2) else [])+([f'{int(m.group(3)):02d}'] if m.group(3) else []))
def headyear(sec):
    m=re.fullmatch(r'(%s{4})年'%NUMC,sec.strip())
    return zhnum(m.group(1)) if m else None
