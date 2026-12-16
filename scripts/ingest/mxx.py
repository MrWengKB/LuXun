import re,os,html as H
from mk import *
import extract
def cdate(s):
    m=re.search(r'(%s{4})年(?:(%s)月)?(?:(%s)[日号])?'%(NUMC,NUM,NUM),s)
    if not m: return None
    y=zhnum(m.group(1)); mo=zhnum(m.group(2)) if m.group(2) else None; d=zhnum(m.group(3)) if m.group(3) else None
    if not y or not 1881<=y<=1936: return None
    r=f'{y:04d}'
    if mo and mo<=12: r+=f'-{mo:02d}'
    if mo and d and d<=31: r+=f'-{d:02d}'
    return r
def load(n):
    t=open('/tmp/mx/%s'%n,encoding='utf-8').read()
    m=re.search(r"<p class='title1'>(.*?)</p>",t,re.S)
    if not m: return None
    title=re.sub(r'〔\d+〕','',re.sub(r'<[^>]+>','',m.group(1))).strip()
    rest=t[m.end():]
    cut=re.search(r'<hr color="#C0C0C0"',rest)
    body=rest[:cut.start()] if cut else rest
    body=body[:body.rfind('</td>')] if '</td>' in body else body
    notes=rest[cut.start():] if cut else ''
    notes=re.sub(r'<[^>]+>','',notes)
    n1=re.search(r'〔1〕(.*?)(?=〔2〕|$)',notes,re.S)
    n1=n1.group(1) if n1 else ''
    return title,body,n1
def to_html(body):
    body=re.sub(r'<table.*?</table>','',body,flags=re.S)
    paras=re.split(r'(?:<br>\s*){2,}',body)
    out=[]
    for p in paras:
        p=re.sub(r'<(?!br)[^>]+>','',p)
        p=H.unescape(p)
        p=re.sub(r'〔\d+〕','',p)
        lines=[l.strip(' \t\r\n　') for l in re.split(r'<br>',p)]
        lines=[l for l in lines if l]
        if not lines: continue
        out.append('<p>'+'<br>'.join(lines)+'</p>')
    return extract.S2T.convert(''.join(out))
def facts(n1):
    pub=wr=None
    m=re.search(r'(?:最初|首次|原)(?:发表|刊载|刊登|刊|载|印入|印|连载|登载|收入)(?:于|在)([^。；]{0,80})',n1)
    if m: pub=cdate(m.group(1))
    m=re.search(r'(?:作于|写于|写成于|成于|写作于)([^，。；]{0,30})',n1)
    if m: wr=cdate(m.group(1))
    return pub,wr
def anyyear(n1):
    m=re.search(r'(?:按即|即)?(%s{4})年'%NUMC,n1)
    if m:
        y=zhnum(m.group(1))
        if y and 1881<=y<=1936: return f'{y:04d}'
    return None
if __name__=='__main__':
    for n in ['005.htm','021.htm','038.htm']:
        t,b,n1=load(n); print(t,facts(n1),to_html(b)[:200])
