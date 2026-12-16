import re,ws,json,sys,calendar
sys.path.insert(0,'/home/user/work')
import extract
import footnote_marks
PAGES=['壬子日記','癸丑日記','甲寅日記','乙卯日記','丙辰日記','丁巳日記','戊午日記','己未日記','日記第九','日記第十','日記十一','日記十二','日記十三','日記十四','日記十五','日記十六','日記十七','日記十八','日記十九','日記二十']
MON={'正':1,'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10,'十一':11,'十二':12}
Z='〇一二三四五六七八九'
def dnum(s):
    if not s: return None
    if s=='十': return 10
    if s.startswith('二十'): return 20+(Z.index(s[2]) if len(s)>2 else 0)
    if s.startswith('三十'): return 30+(Z.index(s[2]) if len(s)>2 else 0)
    if s.startswith('十'): return 10+(Z.index(s[1]) if len(s)>1 else 0)
    if len(s)==1 and s in Z: return Z.index(s)
    return None
DAYC=r'(?:二十|三十|十)?[一二三四五六七八九]?|十'
def strip(s):
    while True:
        n=re.sub(r'\{\{[^{}]*\}\}','',s)
        if n==s: return n
        s=n
CUE=re.compile(r'^(?:[上下]午|午前|午後|午后|晨|晚|夜|午)?\s*(?:晴|曇|昙|雨|雪|陰|阴|風|风|霽|霁|雲|云|微|大|冷|熱|热|暖|星期|例假|休假|無事|无事)')
def parse(title,year):
    t=ws.get('魯迅日記/'+title)
    if not t: t=ws.get('鲁迅日记/'+title)
    t=strip(t); t=re.sub(r'<!--.*?-->','',t,flags=re.S); t=re.sub(r'</?onlyinclude>','',t); t=re.sub(r'<[^>]+>','',t)
    simp=extract.is_simp(t)
    parts=re.split(r'^=+\s*(正月|[一二三四五六七八九十]{1,2}月)\s*=+\s*$',t,flags=re.M)
    days=[];problems=[]
    for i in range(1,len(parts),2):
        mname=parts[i][:-1]; mo=MON[mname]; body=parts[i+1]
        body=re.split(r'^=+\s*[註注]釋\s*=+\s*$',body,flags=re.M)[0]
        body=re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]',r'\1',body)
        body=body.replace("'''",'').replace("''",'')
        body=footnote_marks.to_marks(body)  # 註腳號碼含「 4]」「〔2 〕」等變體，見 footnote_marks.py
        body=body.replace('\u3000',' ')
        mdays=calendar.monthrange(year,mo)[1]
        units=[]  # [explicit day or None, text]
        for para in re.split(r'\n\s*\n',body):
            para=para.strip()
            if not para: continue
            m=re.match(r'^(%s)日'%DAYC,para)
            if m and dnum(m.group(1)): d=dnum(m.group(1)); start=m.end()
            else: d=None; start=0
            pos=start;curd=d
            for m2 in re.finditer(r'(?:(?<=\u0001)|(?<=。))\s*(%s)日'%DAYC,para):
                d2=dnum(m2.group(1))
                if d2 and (curd is None or curd<d2<=curd+3) and m2.start()>=pos:
                    units.append([curd,para[pos:m2.start(1)]]); curd=d2; pos=m2.end()
            units.append([curd,para[pos:]])
        # 月內日期大幅回落 → 缺漏的月標題，視為下一個月
        units=[u for u in units if not re.match(r'^(?:一九|二〇)[〇○零一二三四五六七八九]{2}年',u[1].strip()) or u[0] is not None]
        units=[u for u in units if u[1].strip() not in ('','=')]
        chunks=[];curc=[];lastd=0
        anch=[k for k,u in enumerate(units) if u[0] is not None]
        for k,u in enumerate(units):
            if u[0] is not None and lastd>20 and u[0]<lastd-8:
                ai=anch.index(k); nxt=[units[j][0] for j in anch[ai+1:ai+3]]
                if len(nxt)==2 and u[0]<nxt[0]<nxt[1]:
                    chunks.append(curc); curc=[]; lastd=0
            if u[0] is not None: lastd=u[0]
            curc.append(u)
        chunks.append(curc)
        for ci,chunk in enumerate(chunks):
            m2=mo+ci
            if m2>12: problems.append((mo,'月份溢出',chunk[0][1][:30])); continue
            if ci>0: problems.append((mo,'缺月標題，後半併入 %d 月'%m2,chunk[0][1][:20]))
            days.extend(place(chunk,year,m2,problems))
    return days,simp,problems
def place(units,year,mo,problems):
        days=[]
        mdays=calendar.monthrange(year,mo)[1]
        # 以明確日期為錨，分配無日期段落
        res=[]  # (day,text,inferred)
        last=0;i0=0;n=len(units)
        anchors=[k for k,u in enumerate(units) if u[0] is not None]
        bounds=anchors+[n]
        k=0
        prev_day=0
        def assign(seg,lo,hi):
            # seg: 無日期段落索引；可用日期 lo..hi（含）
            g=hi-lo+1
            if g<=0: return {}
            if len(seg)<=g:
                # 每段新的一天，自 lo 起
                return {idx:lo+j for j,idx in enumerate(seg)}
            # 段落多於日數：挑 g 段作為新的一天（優先有天氣開頭者），其餘併入前段
            score=sorted(seg,key=lambda idx:(0 if CUE.match(units[idx][1].strip()) else 1,idx))[:g]
            score=sorted(score)
            return {idx:lo+j for j,idx in enumerate(score)}
        # 錨之前
        first_anchor=anchors[0] if anchors else n
        segs=[(0,first_anchor,1,(units[first_anchor][0]-1) if anchors else mdays)]
        for ai,a_idx in enumerate(anchors):
            nxt=anchors[ai+1] if ai+1<len(anchors) else n
            lo=units[a_idx][0]+1
            hi=(units[nxt][0]-1) if ai+1<len(anchors) else mdays
            segs.append((a_idx+1,nxt,lo,hi))
        final={}
        for (s0,s1,lo,hi) in segs:
            seg=list(range(s0,s1))
            if not seg: continue
            mp=assign(seg,lo,hi)
            final.update(mp)
        cur=None;out=[]
        for k,u in enumerate(units):
            if u[0] is not None: out.append([u[0],u[1],False])
            elif k in final: out.append([final[k],u[1],True])
            else:
                if out: out[-1][1]+=' '+u[1]
                else: problems.append((mo,'開頭無日期段落',u[1][:20]))
        last=0
        for dd,txt,inf in out:
            txt=txt.replace('\u0001','').strip(); txt=re.sub(r'\s+',' ',txt)
            for lo in footnote_marks.leftovers(txt): problems.append((mo,'疑似註腳殘留',lo))
            fixed=None
            if dd<=last:
                fixed=dd; dd=last+1
            if dd>mdays: problems.append((mo,'無法安置（原標%s）'%(fixed or dd),txt[:40])); continue
            e={'date':'%04d-%02d-%02d'%(year,mo,dd),'raw':txt,'inferred':inf}
            if fixed: e['fixedFrom']=fixed
            days.append(e); last=dd
        return days
if __name__=='__main__':
    tot=0
    for i,p in enumerate(PAGES):
        y=1912+i
        d,simp,pr=parse(p,y); tot+=len(d)
        print(y,p,len(d),'simp' if simp else 'trad',d[0]['date'] if d else None,d[-1]['date'] if d else None,'infer',sum(x['inferred'] for x in d),'prob',len(pr),pr[:2])
    print(tot)
