import pickle,re,json,os,collections,shutil
import mk
colls,works,rep=pickle.load(open('/tmp/mk4.pkl','rb'))
MAN={('buyi-qita','致國務院國徽擬圖說明書'):(1912,'written','1912-08','據篇名「民國元年8月」'),
 ('buyi-guji','《唐宋傳奇集》稗邊小綴'):(1927,'edited',None,'《唐宋傳奇集》1927年編成'),
 ('buyi-guji','《唐宋傳奇集》序例'):(1927,'edited',None,'《唐宋傳奇集》1927年編成'),
 ('liangdishu','第一集'):(1925,'written','1925-03','1925年3月至7月通信'),
 ('liangdishu','第二集'):(1926,'written','1926-09','1926年9月至1927年7月通信，以起年繫'),
 ('buyi-yiwen','月界旅行'):(1903,'estimated',None,'據譯本出版年'),('buyi-yiwen','桃色的云'):(1922,'estimated',None,'據譯本年份'),
 ('buyi-yiwen','現代日本小說集'):(1923,'estimated',None,'據譯本年份'),('buyi-yiwen','苦闷的象征'):(1924,'estimated',None,'據譯本年份'),
 ('buyi-yiwen','出了象牙之塔'):(1925,'estimated',None,'據譯本年份'),('buyi-yiwen','十月'):(1932,'estimated',None,'據譯本年份'),
 ('buyi-yiwen','表'):(1935,'estimated',None,'據譯本年份'),('buyi-yiwen','死魂灵'):(1935,'estimated',None,'據譯本年份'),
 ('buyi-shi','祭書神文'):(1901,'estimated',None,'庚子除夕（農曆）換算為公曆1901年2月；待核'),
 ('buyi-shi','別諸弟三首——辛丑二月並跋'):(1901,'written','1901-03','辛丑二月（農曆）→1901年3–4月'),
}
GUJI={'謝承《後漢書》序':1915,'［附］關於汪輯本《謝承後漢書》':1915,'［附］汪輯本《謝承後漢書》校記':1915,'謝沈《後漢書》序':1915,'虞預《晉書》序':1915,
 '《雲谷雜記》跋':1914,'《雲谷雜記》序':1914,'《志林》序':1914,'《廣林》序':1914,'《任子》序':1914,'《魏子》序':1914,'《百喻經》校後記':1914,'《寰宇貞石圖》整理後記':1915}
NOTE={'xiaoshuoshilue':'1923年上冊、1924年下冊出版，講稿成於1920—1924年，各篇統繫於1924（待核）',
 'hanwenxue':'1926年廈門大學講義，統繫於1926','xiaoshuojiuwen':'1926年出版','guxiaoshuo':'輯成於1909—1911年，統繫於1911',
 'jikang':'校訂本1913年起、1924年完成，統繫於1924（待核）'}
for w in works:
    k=(w['collection'],w['title'])
    if k in MAN:
        y,b,d,n=MAN[k]; w['year']=y; w['yearBasis']=b; w['yearNote']=n
        if d and b=='written': w['written']={'date':d,'calendar':'solar','source':n}
    elif w['collection']=='buyi-guji' and w['title'] in GUJI:
        w['year']=GUJI[w['title']]; w['yearBasis']='estimated'; w['yearNote']='輯校古籍序跋，成於1914—1915年間，年份待核'
    elif w['yearBasis']=='edited' and w['collection'] in NOTE: w['yearNote']=NOTE[w['collection']]
# interpolate remaining edited in buyi-*
byc=collections.defaultdict(list)
for w in works: byc[w['collection']].append(w)
for c,l in byc.items():
    if not c.startswith('buyi-'): continue
    for i,w in enumerate(l):
        if w['yearBasis']=='edited' and not (w['collection']=='buyi-guji'):
            prev=next((x for x in reversed(l[:i]) if x['yearBasis']!='edited'),None); nxt=next((x for x in l[i+1:] if x['yearBasis']!='edited'),None)
            src=prev or nxt
            if src: w['year']=src['year']; w['yearBasis']='estimated'; w['yearNote']='無日期線索，依鄰近篇目編次推定'
# stats & validation
bad=[w for w in works if not (1881<=w['year']<=1936)]
print('out of range',[(w['id'],w['title'],w['year']) for w in bad])
print(collections.Counter(w['yearBasis'] for w in works))
pickle.dump((colls,works,rep),open('/tmp/mk5.pkl','wb'))
