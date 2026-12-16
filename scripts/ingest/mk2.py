import re,json,os,sys,hashlib
import ws,toc,extract
from mk import *
GEN={'題記','序言','小引','後記','題辭','自序','序','跋','附記','前記','引言','題詞','序文','校後記','小序'}
FRONT={'題記','序言','小引','題辭','自序','序','引言','題詞','序文','小序','前記'}
KS=re.compile(r'(序|序言|序例|跋|題記|小引|引言|後記|前記|附記|題辭|題詞|校記|校後記|整理後記|識語|補記|按語|說明書|附注|附識|譯後記|考)(［.*］|（.*）|\(.*\))?[》〉]?$')
LET=re.compile(r'^(通[訊信讯]|致|復|复|給|给|答.*君|來信|来信)')
def conv_t(t):
    return extract.S2T.convert(t) if extract.is_simp(t) else t
def poem_set():
    s=set()
    for sec,t,d,r in toc.links('魯迅詩集')[0]: s.add(norm(t))
    return s
PEND=[]
CHRONO={'huagai','huagaixu','eryi','sanxian','erxin','weiziyou','nanqiang','zhunfengyue','bianwen','qiejieting','qiejieting2','qiejietingmo','refeng','fen','yecao','zhaohua','panghuang','nahan','gushixinbian'}
FB={'xiaoshuojiuwen':1926,'hanwenxue':1926,'guxiaoshuo':1911,'jikang':1924,'jiwaijishiyi':1936,'buyi-guji':1936,'buyi-yiwen':1936,'buyi-shi':1936,'buyi-qita':1936,'buyi-jiwai':1936,'xiaoshuoshilue':1924,'liangdishu':1933}
RUN={}
START={'huagai':1925,'huagaixu':1926,'eryi':1927,'sanxian':1927,'erxin':1930,'weiziyou':1933,'nanqiang':1932,'zhunfengyue':1933,'bianwen':1934,'qiejieting':1934,'qiejieting2':1935,'qiejietingmo':1936}
def shingles(t):
    t=extract.T2S.convert(re.sub(r'[\s\W_]','',t))[:400]
    return {t[i:i+4] for i in range(max(1,len(t)-3))}
def main():
    seen_s=[]
    for k,v in START.items(): RUN[k]=(v,None)
    POEM=poem_set()
    colls=[];works=[];seen_t=set();seen_h={};log=collections=None
    report={'missing':[],'dups':[],'conflict':[],'fallback':[],'nodate':[],'inline':[]}
    ctr={}
    for cid,wt,vol,kind,cy in C:
        wikis=WIKI.get(cid,[wt]) if cid in WIKI else [wt]
        if isinstance(wikis,str): wikis=[wikis]
        coll={'id':cid,'title':wt if cid!='yecao' else '野草','vol1938':vol,'published':{'year':cy},'order':len(colls)}
        if cid=='huagaixu': coll['title']='華蓋集續編'
        colls.append(coll)
        items=[]  # (pos,front?,sec,title,target or None,html or None)
        pos=0
        for w in wikis:
            # inline sections
            r=extract.parse(w)
            if r:
                meta,html=r; html=extract.post(html)
                parts=re.split(r'(?=<h2>)',html)
                for p in parts:
                    m=re.match(r'<h2>(.*?)</h2>(.*)',p,flags=re.S)
                    if not m: continue
                    H,body=m.group(1).strip(),m.group(2)
                    if re.search(r'目[錄录]|^[〇一二三四五六七八九]{4}年$',H): continue
                    if len(plain(body).strip())<40 or body.count('<li>')>3: continue
                    title=H if not (H in GEN) else f'《{coll["title"]}》{H}'
                    if cid=='yecao':
                        if '題辭' in H: PEND.append((title,body))
                        continue
                    items.append([(-1 if H in FRONT else 9999999)+len(items),'',title,None,body,None])
            for sec,t,d,rest in toc.links(w)[0]:
                pos+=1
                if t in (wikis+['吶喊','野草','野艸']) and cid!='nahan': continue
                ry=re.search(r'[（(](\d{4})年',rest); rest2=re.sub(r'[（(]\d{4}年[^）)]*[）)]','',rest).strip()
                title=conv_t(d+(' '+rest2 if rest2 else ''))
                if d==t.split('/')[-1] or True: pass
                items.append([pos,sec,title,t,None,int(ry.group(1)) if ry else None])
        if cid=='eryi': items.append([5000,'','魏晋風度及文章與藥及酒之關係','魏晋风度及文章与药及酒之关系',None,None])
        if cid=='buyi-qita':
            items.append([1,'','致國務院國徽擬圖說明書','致國務院國徽擬圖說明書 (民國元年8月)',None,None])
            for tt,bb in PEND: items.append([2,'',tt,None,bb,None])
        items.sort(key=lambda x:x[0])
        n=0
        for pos,sec,title,t,body,ry in items:
            hy=(headyear(sec) if sec else None) or ry
            meta={'hdate':None}
            if t:
                if t in seen_t: report['dups'].append((cid,title,t,'同頁面')); continue
                r=extract.parse(t)
                if not r: report['missing'].append((cid,title,t,'無頁面')); continue
                meta,html=r; body=extract.post(html)
            txt=plain(body).strip()
            if len(txt)<25:
                report['missing'].append((cid,title,t,'正文過短')); continue
            sh=shingles(txt); dupof=None
            if len(sh)>30:
                for sh2,nm in seen_s:
                    if len(sh2)>30 and len(sh&sh2)/len(sh|sh2)>0.6: dupof=nm;break
            if dupof:
                report['dups'].append((cid,title,t,'與 '+dupof+' 正文相同')); continue
            seen_s.append((sh,f'{cid}/{title}'))
            if t: seen_t.add(t)
            n+=1
            wid=f'{cid}-{n:03d}'; seen_h[wid]=1
            # 繫年
            hd=hdate_parse(meta.get('hdate'))
            hdy=int(hd[:4]) if hd else None
            run=RUN.get(cid)
            if run and cid in CHRONO and not hy and hdy!=run[0]: hdy=None; hd=None
            hyear=hy or (hdy if hdy and (not run or abs(hdy-run[0])<=1) else (run[0] if run else None))
            sd=sigdate(body,hyear)
            year=None;basis=None;written=None;published=None;ynote=None
            sdate=sd[0] if sd else None
            sy=int(sdate[:4]) if sdate else None
            md_only = bool(sd) and bool(re.match(r'^[〇○零一二三四五六七八九十]+月',sd[1].lstrip('（(〔 \u3000')))
            if md_only and not hy and run:
                mo=int(sdate[5:7])
                if run[1] and mo<run[1]-6 and not (hdy and hdy==run[0]): yy=run[0]+1
                elif hdy and abs(hdy-run[0])<=1: yy=hdy
                else: yy=run[0]
                sdate=f'{yy:04d}'+sdate[4:]; sy=yy; ynote='年份依集內編次與篇首日期推定'
            if sy and hy and sy!=hy:
                report['conflict'].append((wid,title,f'署{sdate} 小標{hy}',sd[1][:30]))
                if re.search(r'補|附記|後記|追記|校|再記|又記',sd[1]) or not (len(sd[1])<=25 and re.match(r'^[（(〔]?(一九|19)',sd[1])): year,basis=hy,'heading'
                else: year,basis=sy,'written'
            elif sy: year,basis=sy,'written'
            elif hy: year,basis=hy,'heading'
            elif hd: year,basis=hdy,'written'
            elif cid in CHRONO and RUN.get(cid): year,basis=RUN[cid][0],'estimated'; ynote='無日期，依集內編年次序推定'; report['fallback'].append((wid,title,'依編次推定',year))
            else: year,basis=min(cy,FB.get(cid,cy)),'edited'; report['fallback'].append((wid,title,'無日期，採集編定年',min(cy,FB.get(cid,cy))))
            if basis=='written' and sdate and int(sdate[:4])==year: written={'date':sdate,'calendar':'solar','source':'文末署'}
            front=(t is None) or bool(KS.search(title.strip())) or title.strip() in GEN
            if front: pass
            elif basis in('written','heading') and sdate and len(sdate)>=7: RUN[cid]=(year,int(sdate[5:7]) if len(sdate)>=7 and int(sdate[:4])==year else None)
            elif basis in('written','heading','published'): RUN[cid]=(year,RUN.get(cid,(0,None))[1] if RUN.get(cid) and RUN[cid][0]==year else None)
            if basis=='written' and not written and hd and hd[:4]==str(year): written={'date':hd,'calendar':'solar','source':'維基文庫篇首日期'}
            if basis=='edited' or (basis=='published' and not t): pass
            k=kind
            if cid in('jiwaiji','jiwaijishiyi','buyi-jiwai','buyi-guji','buyi-yiwen','buyi-qita','fen','refeng','huagai','huagaixu','eryi','sanxian','erxin','weiziyou','nanqiang','zhunfengyue','bianwen','qiejieting','qiejieting2','qiejietingmo'):
                if t and norm(t) in POEM or (t and norm(title) in POEM): k='詩'
                elif KS.search(title.strip()): k='序跋'
                elif LET.search(title): k='書信'
            if cid=='buyi-shi': k='詩'
            if cid=='liangdishu': k='書信'
            if cid in('nahan','panghuang','gushixinbian') and (not t or KS.search(title)): k='序跋'
            if cid in('yecao','zhaohua') and (not t or KS.search(title)): k='序跋'
            w={'id':wid,'title':title,'collection':cid,'vol1938':vol,'kind':k,'order':n,'year':year,'yearBasis':basis}
            if sec and not hy: w['group']=conv_t(sec)
            elif hy: w['group']=sec
            if written: w['written']=written
            if published: w['published']=published
            w['source']={'name':'維基文庫','url':'https://zh.wikisource.org/wiki/'+(t or (wikis[0] if wikis else wt)).replace(' ','_')}
            if ynote: w['yearNote']=ynote
            w['_text']=body
            works.append(w)
    return colls,works,report
if __name__=='__main__':
    colls,works,report=main()
    import pickle; pickle.dump((colls,works,report),open('/tmp/mk.pkl','wb'))
    print(len(works),{k:len(v) for k,v in report.items()})
