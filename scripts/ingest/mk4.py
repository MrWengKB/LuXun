import pickle,re,json,os,collections,glob
import mk,mxx,mxfacts,extract
from mk import *
import mk2
colls,works,rep=pickle.load(open('/tmp/mk3.pkl','rb'))
POEM=mk2.poem_set()
idx=open('/tmp/mx/000.htm',encoding='utf-8').read() if False else open('/tmp/mx/000.htm',encoding='utf-8').read()
files=re.findall(r'<a href="(\d+\.htm)">',idx)
exist=[(w['id'],mk2.shingles(mk.plain(w['_text'])),mxfacts.n(w['title'])) for w in works]
n=sum(1 for w in works if w['collection']=='buyi-jiwai')
add=[];skip=[];LAST=[1903]
for f in files:
    if f=='001.htm': continue
    r=mxx.load(f)
    if not r: skip.append((f,'解析失敗'));continue
    title,body,n1=r
    html=mxx.to_html(body); txt=mk.plain(html)
    title=extract.S2T.convert(title)
    if len(txt.strip())<20: skip.append((f,title,'過短'));continue
    sh=mk2.shingles(txt); dup=None
    for wid,s2,tn in exist:
        if tn==mxfacts.n(title) or (len(sh)>30 and len(s2)>30 and len(sh&s2)/len(sh|s2)>0.6): dup=wid;break
    if dup: skip.append((f,title,'已有 '+dup));continue
    pub,wr=mxx.facts(n1)
    sd=mk.sigdate(html,None)
    year=None;basis=None;written=None;published=None
    if sd and len(sd[0])>=7 and re.match(r'^\d{4}',sd[0]) and 1881<=int(sd[0][:4])<=1936: year,basis=int(sd[0][:4]),'written'; written={'date':sd[0],'calendar':'solar','source':'文末署'}
    elif wr: year,basis=int(wr[:4]),'written'; written={'date':wr,'calendar':'solar','source':'據注釋所記作文日期'}
    elif pub: year,basis=int(pub[:4]),'published'
    elif mxx.anyyear(n1): year,basis=int(mxx.anyyear(n1)),'estimated'; rep['fallback'].append(('buyi-jiwai',title,'據注釋提及年份推定',year))
    else: year,basis=LAST[0],'estimated'; rep['fallback'].append(('buyi-jiwai',title,'據前後篇編次推定',LAST[0]))
    if basis!='estimated' or mxx.anyyear(n1): LAST[0]=year
    if pub: published={'date':pub,'source':'據注釋所記首次發表日期'}
    n+=1; wid=f'buyi-jiwai-{n:03d}'
    kind='雜文'
    if mk2.norm(title) in POEM: kind='詩'
    elif mk2.KS.search(title.strip()): kind='序跋'
    elif mk2.LET.search(title): kind='書信'
    w={'id':wid,'title':title,'collection':'buyi-jiwai','vol1938':None,'kind':kind,'order':n,'year':year,'yearBasis':basis,
       'source':{'name':'中文馬克思主義文庫（《魯迅全集》人民文學出版社版錄入）','url':'https://www.marxists.org/chinese/reference-books/luxun/24/'+f,'note':'維基文庫未錄入；已刪去注釋，僅取正文'}}
    if written: w['written']=written
    if published: w['published']=published
    w['_text']=html
    works.append(w); add.append(w)
    exist.append((wid,sh,mxfacts.n(title)))
print(len(add),len(skip))
for s in skip: print(s)
pickle.dump((colls,works,rep),open('/tmp/mk4.pkl','wb'))
import collections as C
print(C.Counter(w['yearBasis'] for w in add))
