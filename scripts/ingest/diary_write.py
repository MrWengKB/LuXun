import json,re,os,sys,collections
sys.path.insert(0,'/home/user/work')
import diary_parse as D,extract
R='/home/user/luxun'
os.makedirs(f'{R}/data/diary',exist_ok=True)
WC=re.compile(r'[晴曇昙雲云陰阴雨雪風风霧雾霽霁雹雷冷熱热暖]')
def split_weather(t):
    m=re.match(r'^([^。]{1,12})。(.*)$',t)
    if m and WC.search(m.group(1)) and not re.search(r'[得往寄買买收來来]',m.group(1)): return m.group(1),m.group(2).strip()
    return '',t
rep={'problems':[],'inferred':[],'fixed':[],'gaps':[]}
for i,p in enumerate(D.PAGES):
    y=1912+i
    days,simp,pr=D.parse(p,y)
    for x in pr: rep['problems'].append((y,)+tuple(x))
    out=[]
    for d in days:
        raw=d['raw']
        raw=re.sub(r'^一九[〇○零一二三四五六七八九]{2}年.*','',raw) if False else raw
        if simp: raw=extract.S2T.convert(raw)
        raw=raw.replace('覆信','復信')
        w,txt=split_weather(raw)
        e={'date':d['date'],'weather':w,'text':txt}
        if d['inferred']: e['flag']='維基文庫原文缺日期標記，依前後日序推定'; rep['inferred'].append(d['date'])
        if d.get('fixedFrom'): e['flag']='維基文庫原標「%s日」與日序不合，已依序改正'%d['fixedFrom']; rep['fixed'].append((d['date'],d['fixedFrom']))
        out.append(e)
    seen={};dd=[]
    for e in out:
        if e['date'] in seen:
            rep['problems'].append((y,0,'重複日期 '+e['date'],e['text'][:20]))
            if len(e['text'])>len(seen[e['date']]['text']): seen[e['date']].update(e)
            continue
        seen[e['date']]=e; dd.append(e)
    out=dd
    if not out: rep['gaps'].append((y,'維基文庫該年為空頁')); continue
    # 缺日
    import datetime
    have={e['date'] for e in out}
    d0=datetime.date.fromisoformat(out[0]['date']); d1=datetime.date.fromisoformat(out[-1]['date'])
    miss=[]; cur=d0
    while cur<=d1:
        if cur.isoformat() not in have: miss.append(cur.isoformat())
        cur+=datetime.timedelta(days=1)
    if miss: rep['gaps'].append((y,f'缺 {len(miss)} 日：'+('、'.join(miss[:6])+('…' if len(miss)>6 else ''))))
    meta={'year':y,'source':'維基文庫《魯迅日記》','page':p}
    if y==1922: meta.update({'gap':True,'note':'原稿已佚（一般認為 1941 年許廣平被日軍拘捕時失落），一九五一年影印本付闕。維基文庫目前只錄入 1 月，應為摘錄本，尚待查證其來源。'})
    json.dump({'year':y,'meta':meta,'days':out},open(f'{R}/data/diary/{y}.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
json.dump(rep,open(f'{R}/data/review/diary.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print({k:len(v) for k,v in rep.items()}); print(rep['gaps'])
