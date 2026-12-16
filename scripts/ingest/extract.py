import re,ws
from bs4 import BeautifulSoup,NavigableString,Tag
import opencc
S2T=opencc.OpenCC('s2t'); T2S=opencc.OpenCC('t2s')
AMBIG=set('于后里干余台云斗系只发钟征出向表松制面划卷据历')
_simp=None
def simp_chars():
    global _simp
    if _simp is None:
        s=set()
        for cp in range(0x4e00,0x9fff):
            c=chr(cp)
            if T2S.convert(c)==c and S2T.convert(c)!=c and c not in AMBIG: s.add(c)
        _simp=s
    return _simp
def is_simp(txt):
    sc=simp_chars(); n=sum(1 for c in txt if c in sc)
    return n>=2 and n/ max(1,len(txt))>0.004
def s2t(txt):
    """OpenCC s2t，但魯迅用字「着」「著」不同，兩字原樣保留。"""
    return S2T.convert(txt.replace('着', '\ue008').replace('著', '\ue009')).replace('\ue008', '着').replace('\ue009', '著')
def conv(txt):
    return s2t(txt) if is_simp(txt) else txt
KEEP={'p','br','h2','h3','h4','h5','blockquote','ul','ol','li','dl','dt','dd','b','i','em','small','sup','sub','u','table','tr','td','th','tbody','hr','div','span'}
def bad(el):
    if not isinstance(el,Tag): return False
    cl=' '.join(el.get('class',[])); st=el.get('style','') or ''
    return el.name in('style','link','meta','script','img','figure','audio','source','sup' if False else 'zzz') or \
      any(k in cl for k in('pagenum','ws-noexport','noprint','license','ambox','mw-editsection','sisitem','navbox','wst-zzz')) or el.get('id') in('headerContainer','plainSister')
def clean(el,out):
    for c in list(el.children):
        if isinstance(c,NavigableString):
            if c.__class__.__name__=='Comment': continue
            out.append(re.sub(r'​','',str(c))); continue
        if bad(c): continue
        if c.name=='a':
            clean(c,out); continue
        if c.name=='span':
            st=c.get('style','') or ''
            if 'underline' in st and 'wavy' in st: out.append('<span class="wv">'); clean(c,out); out.append('</span>')
            elif 'underline' in st: out.append('<span class="zm">'); clean(c,out); out.append('</span>')
            elif 'inline-size:2em' in st or 'inline-block' in st: clean(c,out)
            else: clean(c,out)
            continue
        if c.name=='div':
            cl=c.get('class',[])
            if 'mw-heading' in cl:
                h=c.find(re.compile('h[2-6]'))
                if h: out.append('<%s>%s</%s>'%(h.name,''.join(['',h.get_text()]).strip(),h.name))
                continue
            clean(c,out); continue
        if c.name in KEEP:
            tag=c.name
            if tag=='br': out.append('<br>'); continue
            out.append('<%s>'%tag); clean(c,out); out.append('</%s>'%tag)
        else: clean(c,out)
def parse(title):
    h=ws.get(title,'render')
    if not h: return None
    s=BeautifulSoup(h,'lxml'); root=s.select_one('.mw-parser-output')
    hd=root.select_one('#headerContainer')
    meta={'header':hd.get_text(' ',strip=True) if hd else ''}
    m=re.search(r'作者：\s*\S+\s+((?:\d{3,4}年(?:\d{1,2}月(?:\d{1,2}日)?)?)|(?:中華民國.*?年))',meta['header'])
    meta['hdate']=m.group(1) if m else None
    out=[]; clean(root,out); html=''.join(out)
    return meta,html
def post(html):
    # drop annotation paragraphs 〔n〕 and inline markers
    html=re.sub(r'<p>\s*(?:<br>)?\s*〔\d+〕.*?</p>','',html,flags=re.S)
    html=re.sub(r'〔\d+〕','',html)
    html=re.sub(r'<p>\s*(?:<br>)?\s*</p>','',html)
    html=re.sub(r'<p>(.*?)</p>',lambda m:'<p>'+conv(m.group(1))+'</p>',html,flags=re.S)
    html=re.sub(r'<(h[2-5])>(.*?)</\1>',lambda m:'<%s>%s</%s>'%(m.group(1),conv(m.group(2)),m.group(1)),html)
    html=re.sub(r'<(li|dd|dt|td|blockquote)>(.*?)</\1>',lambda m:'<%s>%s</%s>'%(m.group(1),conv(m.group(2)),m.group(1)),html,flags=re.S)
    return html
if __name__=='__main__':
    import sys
    m,h=parse(sys.argv[1]); print(m); print(post(h)[:int(sys.argv[2]) if len(sys.argv)>2 else 1500])
