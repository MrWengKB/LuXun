import re,html,json,sys
sys.path.insert(0,'/home/user/luxun/scripts')
import lxcal,opencc
S2T=opencc.OpenCC('s2t')
t=open('/tmp/xu.htm',encoding='utf-8').read()
body=t[t.index('凡例'):]
body=re.sub(r'<br\s*/?>','\n',body); body=re.sub(r'</p>','\n',body); body=re.sub(r'<[^>]+>','',body); body=html.unescape(body)
lines=[re.sub(r'\s+','',l) for l in body.split('\n')]
lines=[l for l in lines if l]
# 起於第一個年首
st=next(i for i,l in enumerate(lines) if l.startswith('民国前三十一年'))
lines=lines[st:]
fixes=[('辛已','辛巳'),('癸己','癸巳'),('年四年','廿四年'),('己酋','己酉'),('二十七年','二十七岁'),('一九零','一九〇'),('二七年（一九零','')]
HD=re.compile(r'^.{1,14}年（.*?(一[八九][〇零一二三四五六七八九]{2})年）(.{1,6}岁|二十七年)$')
entries={};cur=None;pend=[]
for l in lines:
    if l.startswith('（原载') or l=='回主页': break
    if l.startswith('注：'): continue
    l=l.replace('一九零','一九〇')
    if '年）' in l and len(l)<45: l=l.replace('零','〇')
    m=HD.match(l)
    if m:
        y=int(''.join(str('〇一二三四五六七八九'.index(c)) for c in m.group(1).replace('零','〇')))
        cur=y; entries[y]={'head':l,'paras':[]}; continue
    if cur: entries[cur]['paras'].append(l)
# 合併被折行切開的段落（段首非標點且前段未以句末標點結束）
for y,e in entries.items():
    ps=[];
    for p in e['paras']:
        if ps and not re.search(r'[。！？”）]$',ps[-1]): ps[-1]+=p
        else: ps.append(p)
    e['paras']=ps
DAY=r'(初[一二三四五六七八九十]|十[一二三四五六七八九]?|二十[一二三四五六七八九]?|廿[一二三四五六七八九]?|三十)'
LUN=re.compile(r'([闰閏]?)(十二|十一|正|一|二|三|四|五|六|七|八|九|十)月(?:'+DAY+r'日?)?')
MON={'正':1,'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10,'十一':11,'十二':12}
def dnum(s):
    if s.startswith('初'): return {'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9,'十':10}[s[1]]
    if s.startswith('廿'): return 20+('一二三四五六七八九'.index(s[1])+1 if len(s)>1 else 0)
    if s=='三十': return 30
    if s.startswith('二十'): return 20+('一二三四五六七八九'.index(s[2])+1 if len(s)>2 else 0)
    if s.startswith('十'): return 10+('一二三四五六七八九'.index(s[1])+1 if len(s)>1 else 0)
cross=[]
def conv(text,y):
    def rep(m):
        leap=bool(m.group(1)); mo=MON[m.group(2)]; d=dnum(m.group(3)) if m.group(3) else None
        try:
            if d:
                s=lxcal.lunar_to_solar(y,mo,d,leap); disp=f'公曆{s.year}年{s.month}月{s.day}日'
                if s.year!=y: cross.append((y,s,m.group(0)))
            else:
                a,b=lxcal.lunar_month_range(y,mo,leap)
                disp=(f'公曆{a.year}年{a.month}月' if (a.year,a.month)==(b.year,b.month) else f'公曆{a.year}年{a.month}–{b.month}月' if a.year==b.year else f'公曆{a.year}年{a.month}月–{b.year}年{b.month}月')
        except Exception as ex:
            return m.group(0)
        return m.group(0)+f'<span class="conv">〔{disp}〕</span>'
    return LUN.sub(rep,text)
out={}
for y,e in sorted(entries.items()):
    paras=[]
    for p in e['paras']:
        p=p.replace('二十七年','二十七岁')
        p=S2T.convert(p.replace('低北京','抵北京'))
        p=p.replace('闰','閏') # safety
        if y<=1911: p=conv(p,y)
        paras.append('<p>'+p+'</p>')
    out[y]=''.join(paras)
    print(y,len(paras),e['head'][:30])
yrs=json.load(open('/home/user/luxun/data/years.json',encoding='utf-8'))
for e in yrs:
    if e['year'] in out:
        e['xu']=out[e['year']]
        e['xuSource']='據中文馬克思主義文庫錄入本（簡體）轉繁體，已校正明顯的錄入錯字；待對照一九三八年版第二十卷附錄校對'+('；本年月份依許譜原注均為陰曆，括號內為換算後的公曆' if e['year']<=1911 else '')
for (y,s,txt) in cross:
    print('CROSS',y,s,txt)
    nxt=next(e for e in yrs if e['year']==s.year)
    nxt.setdefault('notes',[]).append({'month':str(s.month),'sort':f'{s.month:02d}{s.day:02d}','calendar':'solar','display':f'{s.year}年{s.month}月{s.day}日（農曆{txt.replace("闰","閏")}，許譜列於{y}年）','text':'見'+str(y)+'年許譜所記：'+'曾祖母戴太君卒（年七十九）' if y==1892 else '見'+str(y)+'年許譜'})
json.dump(yrs,open('/home/user/luxun/data/years.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
