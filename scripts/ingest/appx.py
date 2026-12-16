import re,json,os,html
FURN=set('錄附記後校編集全迅魯譜年生先著譯目書續贈耲茳褚當誥謠錢諾潁貎肥錢鲁響委孟')
def clean_page(n):
    t=open(f'/tmp/scan/ocr{n}.txt',encoding='utf-8').read()
    out=[]
    for l in t.split('\n'):
        l=l.strip()
        if not l: continue
        if re.fullmatch(r'[-–—\s~_·.0-9]*\d*[-–—\s]*',l): continue
        if len(l)<=14 and sum(c in FURN for c in l)/len(l)>=0.6: continue
        out.append(l)
    return out
def piece(a,b,skip_first=0):
    ps=[]
    for n in range(a,b+1):
        ls=clean_page(n)
        if n==a: ls=ls[skip_first:]
        if ls: ps.append(f'<p class="pg" data-scan="{n}"><span class="pgno">〔掃描頁{n}〕</span>'+html.escape('，'.join(ls) if False else ''.join(ls))+'</p>')
    return ''.join(ps)
P={'shumu':piece(657,666),'mingzi':piece(667,668),'houji':piece(669,686,2)}
json.dump(P,open('/tmp/appx.json','w',encoding='utf-8'),ensure_ascii=False)
for k,v in P.items(): print(k,len(v)); 
print(re.sub(r'<[^>]+>','',P['mingzi'])[:500])
