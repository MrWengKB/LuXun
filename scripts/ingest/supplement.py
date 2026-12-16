"""補錄維基文庫缺漏篇目：據 Commons《魯迅全集NN (1948).pdf》掃描頁 OCR（ocr.wmcloud.org，OCR 文字暫存 /tmp/scan/ocrVV_N.txt，
由 ocrv.py 取得）。本腳本把 OCR 文字清洗後寫入 data/texts，並登記 works.json / collections.json。可重跑。"""
import json,os,re,html,sys
R=os.path.abspath(os.path.join(os.path.dirname(__file__),'../..'))
S='/tmp/scan'
def commons(v): return f'https://commons.wikimedia.org/wiki/File:%E9%AD%AF%E8%BF%85%E5%85%A8%E9%9B%86{v}_(1948).pdf'
PUNC=set(' .,:;|-—–_~·•?!\'"°`。，、：')
def read(v,n):
    p=f'{S}/ocr{v}_{n}.txt'
    return open(p,encoding='utf-8').read().split('\n') if os.path.exists(p) else []
def clean(v,n,head,minlen=0,first=False,title=None):
    """head：本頁頁眉（版心）可能出現的字集。"""
    out=[]
    L=[l.strip() for l in read(v,n)]
    L=[l for l in L if l]
    for i,l in enumerate(L):
        if re.fullmatch(r'[-–—\s~_·.]*\d*[-–—\s\d.]*',l): continue          # 頁碼
        core=''.join(c for c in l if c not in PUNC)
        if len(core)<=2 and not re.search(r'[0-9]',l) and i<6 and len(out)==0: continue   # 版心直排單字
        hit=sum(c in head for c in core)
        if len(core)<=12 and hit>=max(3,len(core)*0.6): continue                      # 版心
        l=re.sub(r'^[%s ]{3,7}\s+'%re.escape(''.join(head)),'',l) if hit>=3 and re.match(r'^\S{3,7}\s',l) and sum(c in head for c in l.split()[0])>=3 else l
        if len(core)<minlen: continue
        if re.fullmatch(r'[A-Za-z0-9 .,:;\-?!|~°_]+',l) and len(l)<=12: continue      # 孤立 ASCII 雜訊
        out.append(l)
    return out
def body(v,a,b,head,minlen=0,skip_first=0,sep=''):
    ps=[]
    for n in range(a,b+1):
        ls=clean(v,n,head,minlen)
        if n==a: ls=ls[skip_first:]
        if ls: ps.append(f'<p class="pg" data-scan="{n}"><span class="pgno">〔掃描頁{n}〕</span>'+html.escape(sep.join(ls))+'</p>')
    return '\n'.join(ps)
def note(v,a,b,extra=''):
    return (f'<p class="draft-note">【OCR 初稿，待校】本篇據一九三八年版第{int(v)}卷掃描頁（Commons《魯迅全集{v} (1948).pdf》第 {a}–{b} 頁）自動辨識，'
            f'原書標點未能還原，直排分段{extra}尚待對照原圖校對；錯字漏字在所難免。保留一九三八年版舊式用字。</p>\n')
def main():
    colls=json.load(open(f'{R}/data/collections.json',encoding='utf-8'))
    works=json.load(open(f'{R}/data/works.json',encoding='utf-8'))
    have={(w['collection'],w['title']) for w in works}
    added=[]
    def put(w,text):
        if (w['collection'],w['title']) in have: return
        d=f'{R}/data/texts/{w["collection"]}'; os.makedirs(d,exist_ok=True)
        open(f'{d}/{w["id"]}.html','w',encoding='utf-8').write(text.strip()+'\n')
        works.append(w); have.add((w['collection'],w['title'])); added.append(w['title'])
    def src(v,a,b): return {'name':'維基文庫（Commons 掃描）','url':commons(v),'note':f'掃描第 {a}–{b} 頁，OCR 初稿'}
    # ---- 唐宋傳奇集（卷十）
    TS=[('古鏡記','王度',199,207),('補江總白猿傳','無名氏',208,211),('離魂記','陳玄祐',212,213),('枕中記','沈既濟',214,216),
     ('任氏傳','沈既濟',217,224),('編次鄭欽悅辨大同古銘論','李吉甫',227,230),('柳氏傳','許堯佐',231,233),('柳毅傳','李朝威',234,243),
     ('李章武傳','李景亮',244,248),('霍小玉傳','蔣防',249,258),('古嶽瀆經','李公佐',259,260),('南柯太守傳','李公佐',261,268),
     ('廬江馮媼傳','李公佐',269,270),('謝小娥傳','李公佐',271,274),('李娃傳','白行簡',275,283),('三夢記','白行簡',284,286),
     ('長恨傳','陳鴻',287,292),('東城老父傳','陳鴻',293,297),('開元升平源','吳兢',298,300),('鶯鶯傳','元稹',303,309),
     ('周秦行紀','牛僧孺',310,314),('湘中怨辭','沈亞之',315,316),('異夢錄','沈亞之',317,318),('秦夢記','沈亞之',319,321),
     ('無雙傳','薛調',322,327),('上清傳','柳珵',328,330),('楊娼傳','房千里',331,332),('飛烟傳','皇甫枚',333,337),
     ('虬髯客傳','杜光庭',338,342),('冥音錄','無名氏',345,347),('東陽夜怪錄','無名氏',348,357),('靈應傳','無名氏',358,367),
     ('隋遺錄卷上','顏師古',371,374),('隋遺錄卷下','顏師古',375,378),('隋煬帝海山記上','無名氏',379,385),('隋煬帝海山記下','無名氏',386,392),
     ('迷樓記','無名氏',393,397),('開河記','無名氏',398,408),('綠珠傳','樂史',411,415),('楊太真外傳上','樂史',416,424),
     ('楊太真外傳下','樂史',425,433),('流紅記','張實',437,440),('趙飛燕別傳','秦醇',441,446),('譚意歌傳','秦醇',447,454),
     ('王幼玉記','柳師尹',455,460),('王榭傳','無名氏',461,465),('梅妃傳','無名氏',466,470),('李師師外傳','無名氏',471,476)]
    for i,(t,au,a,b) in enumerate(TS,1):
        head=set('宋唐傳奇集夼奋脊岙樂資蔡奮條店腐卷上下'+t+au)
        txt=note('10',a,b)+f'<p class="byline">{au}</p>\n'+body('10',a,b,head,skip_first=0)
        put({'id':f'tangsong-{i:03d}','title':t,'collection':'tangsong','vol1938':10,'kind':'輯校','order':i,'year':1927,'yearBasis':'edited',
             'yearNote':'《唐宋傳奇集》一九二七年編成，統繫於1927','note':f'撰者：{au}。OCR 初稿，待人工校對','source':src('10',a,b)},txt)
    # ---- 會稽郡故書雜集
    KJ=[('虞預會稽典錄',22,75),('鍾離岫會稽後賢傳記',76,81),('賀氏會稽先賢像讚',82,87),('朱育會稽土地記',88,93),('賀循會稽記',94,99),('孔靈符會稽記',100,113),('夏侯曾先會稽地志',114,123)]
    for i,(t,a,b) in enumerate(KJ,3):
        head=set('會稽郡故書雜集卷上下'+t)
        put({'id':f'kuaiji-{i:03d}','title':t,'collection':'kuaiji','vol1938':8,'kind':'輯校','order':i,'year':1915,'yearBasis':'edited',
             'yearNote':'《會稽郡故書雜集》一九一五年刊行，統繫於1915','note':'OCR 初稿，待人工校對（注文密排，已略去 OCR 無法辨識的零碎殘字）','source':src('08',a,b)},
            note('08',a,b,'、小注（原書雙行夾注及校語）')+body('08',a,b,head,minlen=6))
    # ---- 古小說鉤沈
    GX=[('鬼神列傳',442,445,'幽明錄'),('志怪記',446,449,'鬼神列傳'),('集靈記',450,453,'志怪記'),('曹毗志怪',506,509,'異林'),('雜鬼神志怪',538,547,'錄異傳'),('祥異記',548,551,'雜鬼神志怪')]
    nid=32; after={}
    for t,a,b,prev in GX:
        head=set('古小說鉤沈'+t)
        put({'id':f'guxiaoshuo-{nid:03d}','title':t,'collection':'guxiaoshuo','vol1938':8,'kind':'輯校','order':0,'year':1911,'yearBasis':'edited',
             'yearNote':'輯成於1909—1911年，統繫於1911','note':'OCR 初稿，待人工校對（注文密排，已略去 OCR 無法辨識的零碎殘字）','source':src('08',a,b)},
            note('08',a,b,'、小注（原書引書出處等夾注）')+body('08',a,b,head,minlen=6))
        nid+=1
    SEQ=['序','青史子','裴子語林','郭子','笑林','俗說','小說','水飾','列異傳','古異傳','甄異傳','述異記','荀氏靈鬼志','祖台之志怪','孔氏志怪','神怪錄','神錄','齊諧記','幽明錄','鬼神列傳','志怪記','集靈記','漢武故事','妒記','異聞記','玄中記','異林','曹毗志怪','集異記','神異記','續異記','錄異傳','雜鬼神志怪','祥異記','宣驗記','冥祥記','旌異記']
    for w in works:
        if w['collection']=='guxiaoshuo' and w['title'] in SEQ: w['order']=SEQ.index(w['title'])+1
    # ---- 兩地書第三集
    t='第三集（北平—上海，一九二九年五月至六月）'
    put({'id':'liangdishu-003','title':t,'collection':'liangdishu','vol1938':7,'kind':'書信','order':3,'year':1929,'yearBasis':'written',
         'written':{'date':'1929-05','calendar':'solar','source':'集題'},'yearNote':'集內各信寫於1929年5–6月；第一、二集統繫於出版年1933，本集依寫作時間繫於1929',
         'note':'OCR 初稿，待人工校對','source':src('07',332,373)},
        note('07',332,373,'、各信稱謂與署名')+body('07',332,373,set('兩地書第三集北平上海一九二九年五月至六月'),skip_first=0))
    # ---- 無禮與非禮
    t='無禮與非禮'
    if (w:=None) is None:
        put({'id':'jiwaijishiyi-085','title':t,'collection':'jiwaijishiyi','vol1938':7,'kind':'雜文','order':6,'year':1924,'yearBasis':'published','group':'一九二四年',
             'published':{'date':'1924-12-16','venue':'京報副刊'},'note':'譯文（荷蘭 Multatuli 作），魯迅譯；OCR 初稿，待人工校對','source':src('07',622,623)},
            note('07',622,623)+'<p class="byline">荷蘭 Multatuli 作</p>\n'+body('07',622,623,set('集外集拾遺無禮與非禮'),skip_first=0))
        for w in works:
            if w['collection']=='jiwaijishiyi' and w['id']!='jiwaijishiyi-085' and w['order']>=6 and any(a==t for a in added): w['order']+=1
    # ---- 現代電影與有產階級
    t='現代電影與有產階級'
    put({'id':'erxin-039','title':t,'collection':'erxin','vol1938':4,'kind':'學術','order':39,'year':1930,'yearBasis':'written',
         'written':{'date':'1930-01-16','calendar':'solar','source':'文末署（附記）'},'note':'譯文（日本岩崎昶作，並魯迅附記）；OCR 初稿，待人工校對','source':src('04',388,422)},
        note('04',388,422)+'<p class="byline">日本 岩崎昶 作</p>\n'+body('04',388,422,set('二心集現代電影與有產階級'),skip_first=0))
    # ---- 集合介紹
    for c in colls:
        if c['id']=='tangsong': c['intro']='唐宋傳奇小說輯本，魯迅輯校，1927年北新書局出版。維基文庫未錄入，本站據一九三八年版第十卷掃描頁 OCR 補錄（初稿，待校）；《序例》《稗邊小綴》見「補遺・古籍序跋」。'
        if c['id']=='kuaiji': c['intro']='輯校古籍。序與《謝承會稽先賢傳》取自維基文庫，其餘七種據一九三八年版第八卷掃描頁 OCR 補錄（初稿，待校）。'
        if c['id']=='guxiaoshuo': c['intro']='輯校古籍。維基文庫錄31種，另六種（鬼神列傳、志怪記、集靈記、曹毗志怪、雜鬼神志怪、祥異記）據一九三八年版第八卷掃描頁 OCR 補錄（初稿，待校）。'
        if c['id']=='liangdishu': c['intro']='魯迅與許廣平書信集，1933年出版。第一、二集取自維基文庫，第三集據一九三八年版第七卷掃描頁 OCR 補錄（初稿，待校）。'
    json.dump(colls,open(f'{R}/data/collections.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
    json.dump(works,open(f'{R}/data/works.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print('added',len(added),added)
main()
