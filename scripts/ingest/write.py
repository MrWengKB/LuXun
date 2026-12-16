import pickle,re,json,os,shutil,collections
import mk
colls,works,rep=pickle.load(open('/tmp/mk5.pkl','rb'))
OUT='/home/user/luxun'
INTRO={'nahan':'小說集，1923年北新書局出版。','fen':'論文與雜文集，1927年出版。','yecao':'散文詩集，1927年出版。',
 'refeng':'雜感集，1925年出版。','panghuang':'小說集，1926年出版。','zhaohua':'回憶散文集，1928年出版。','gushixinbian':'歷史小說集，1936年出版。',
 'huagaixu':'含《華蓋集續編》及其《補編》（維基文庫作《華蓋集續編補編》）。',
 'qiejietingmo':'含《且介亭雜文末編》及其《附集》（維基文庫另列作《且介亭雜文附集》）。',
 'liangdishu':'魯迅與許廣平書信集，1933年出版。維基文庫僅錄第一、二集，第三集待補。',
 'kuaiji':'輯校古籍。維基文庫僅錄序及兩種，餘待補。','guxiaoshuo':'輯校古籍，維基文庫已錄31種。',
 'tangsong':'維基文庫未錄入，待自1938年版第十卷掃描頁補錄。',
 'buyi-jiwai':'1938年版未收，1952年許廣平編。維基文庫僅錄少數，其餘據中文馬克思主義文庫（1981年版）錄入，已刪去注釋。',
 'buyi-guji':'1938年版未收的輯校序跋（已見於1938年版者不重複）。','buyi-yiwen':'譯本前後魯迅自撰的序、跋、小引、後記與譯者附記（譯文本身不收）。',
 'buyi-shi':'1938年版未收的詩作（已見於《集外集》《集外集拾遺》《野草》者不重複）。','buyi-qita':'其他1938年版未收的篇目。'}
TITLE={'buyi-jiwai':'集外集拾遺補編','buyi-guji':'補遺・古籍序跋','buyi-yiwen':'補遺・譯文序跋','buyi-shi':'補遺・詩','buyi-qita':'補遺・其他'}
for c in colls:
    if c['id'] in TITLE: c['title']=TITLE[c['id']]
    c['intro']=INTRO.get(c['id'],'')
    if c['vol1938'] is None: c['vol1938']=None
colls=[c for c in colls if any(w['collection']==c['id'] for w in works) or c['id']=='tangsong']
for w in works:
    t=w['title']
    import extract
    if any(c in extract.simp_chars() for c in t): t=extract.S2T.convert(t)
    t=re.sub(r'\s*[（(]瞿[^）)]*[）)]','',t)
    if t!=w['title']: w['note']='據維基文庫標示，本篇為瞿秋白所作或合作，魯迅修改署名發表'
    t=re.sub(r'　+',' ',t).strip()
    w['title']=t
for w in works:
    if w['title'].startswith('第一集 北京'): w['title']='第一集（北京，一九二五年三月至七月）'
    if w['title'].startswith('第二集 廈門'): w['title']='第二集（廈門—廣州，一九二六年九月至一九二七年七月）'
for d in ('data/texts',): shutil.rmtree(os.path.join(OUT,d),ignore_errors=True)
ws=[]
for w in works:
    p=os.path.join(OUT,'data/texts',w['collection']); os.makedirs(p,exist_ok=True)
    html=w.pop('_text')
    html=re.sub(r'<p>\s*(</p>)?','<p>',html) if False else html
    open(os.path.join(p,w['id']+'.html'),'w',encoding='utf-8').write(html.strip()+'\n')
    ws.append(w)
json.dump(colls,open(os.path.join(OUT,'data/collections.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
json.dump(ws,open(os.path.join(OUT,'data/works.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
os.makedirs(os.path.join(OUT,'data/review'),exist_ok=True)
json.dump({'missing':rep['missing'],'dups':rep['dups'],'conflict':rep['conflict'],'mxdoubt':rep['mxdoubt']},open(os.path.join(OUT,'data/review/stage2.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(len(ws),len(colls))
