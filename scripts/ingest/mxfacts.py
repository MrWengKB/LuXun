import re,os,html as H
from mk import *
import extract
FOLD={'eryi':'11','sanxian':'12','erxin':'13','nanqiang':'14','weiziyou':'15','zhunfengyue':'16','bianwen':'17','jiwaiji':'22','jiwaijishiyi':'23','buyi-jiwai':'24','buyi-guji':'28','buyi-yiwen':'29','xiaoshuoshilue':'25','hanwenxue':'27'}
def n(t): return re.sub(r'[\s\W_]','',extract.T2S.convert(re.sub(r'〔\d+〕','',t)))
def pagefacts(txt):
    m=re.search(r"<p class='title\d'>(.*?)</p>",txt,re.S)
    if not m: return None
    title=re.sub(r'〔\d+〕','',re.sub(r'<[^>]+>','',H.unescape(m.group(1)))).strip()
    cut=re.search(r'<hr color="#C0C0C0"',txt)
    notes=re.sub(r'<[^>]+>','',H.unescape(txt[cut.start():])) if cut else ''
    n1=re.search(r'〔1〕(.*?)(?=〔2〕|$)',notes,re.S); n1=n1.group(1) if n1 else ''
    pub=wr=None
    import mxx
    pub,wr=mxx.facts(n1)
    return title,pub,wr,n1[:0]
def cdate(s):
    m=re.search(r'(%s{4})年(?:(%s)月)?(?:(%s)[日号])?'%(NUMC,NUM,NUM),s)
    if not m: return None
    y=zhnum(m.group(1)); mo=zhnum(m.group(2)) if m.group(2) else None; d=zhnum(m.group(3)) if m.group(3) else None
    if not y or not 1881<=y<=1936: return None
    r=f'{y:04d}'
    if mo and mo<=12: r+=f'-{mo:02d}'
    if mo and d and d<=31: r+=f'-{d:02d}'
    return r
def folder(cid):
    d=FOLD[cid]; out={}
    idx=open(f'/tmp/mx/{d}_000.htm',encoding='utf-8').read()
    for f in re.findall(r'<a href="(\d+\.htm)">',idx):
        p=f'/tmp/mx/{d}_{f}'
        if not os.path.exists(p): continue
        r=pagefacts(open(p,encoding='utf-8').read())
        if r: out.setdefault(n(r[0]),r[:3])
    return out
if __name__=='__main__':
    f=folder('erxin'); 
    for k,v in list(f.items())[:12]: print(v)
