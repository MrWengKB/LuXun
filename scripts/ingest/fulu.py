"""階段四：1938年版第二十卷附錄（自傳取自補編錄入、其餘三篇為掃描 OCR 初稿）。須在 write.py 之後執行。"""
import json,os,re,shutil
R='/home/user/luxun'
colls=json.load(open(f'{R}/data/collections.json',encoding='utf-8'))
works=json.load(open(f'{R}/data/works.json',encoding='utf-8'))
P=json.load(open('/tmp/appx.json',encoding='utf-8'))
if not any(c['id']=='fulu' for c in colls):
    colls.insert(next(i for i,c in enumerate(colls) if c['id']=='hanwenxue')+1,{'id':'fulu','title':'附錄','vol1938':20,'published':{'year':1936},'order':99,
      'intro':'一九三八年版第二十卷附錄共五篇：《自傳》、許壽裳《魯迅先生年譜》（即本站各年「許壽裳年譜」，見年譜）、《魯迅譯著書目續編》、《魯迅先生的名·號·筆名錄》、許廣平《編校後記》。其中後三篇維基文庫未錄入，這裡是據 Commons 掃描頁 OCR 的初稿，原書標點與表格未能還原，尚待人工校對。《編校後記》作者許廣平卒於一九六八年，在作者死後七十年才進入公有領域的國家和地區，要到二〇三九年。'})
# 1 自傳
w1=next(w for w in works if w['id']=='buyi-jiwai-073')
works.remove(w1)
src=f'{R}/data/texts/buyi-jiwai/buyi-jiwai-073.html'
os.makedirs(f'{R}/data/texts/fulu',exist_ok=True)
shutil.move(src,f'{R}/data/texts/fulu/fulu-001.html')
w1.update({'id':'fulu-001','title':'自傳','collection':'fulu','vol1938':20,'order':1,'note':'一九三八年版第二十卷附錄之一；文本取自中文馬克思主義文庫錄入本，已刪去注釋。'})
works.append(w1)
def add(n,title,key,year,note,pages):
    html=P[key]
    open(f'{R}/data/texts/fulu/fulu-{n:03d}.html','w',encoding='utf-8').write(f'<p class="draft-note">【OCR 初稿】本篇據一九三八年版第二十卷掃描頁（Commons《魯迅全集20 (1948).pdf》第 {pages} 頁）自動辨識，原書標點、表格與分欄尚未還原，錯字漏字在所難免，有待對照原圖校對。</p>\n'+html+'\n')
    works.append({'id':f'fulu-{n:03d}','title':title,'collection':'fulu','vol1938':20,'kind':'序跋','order':n,'year':year,'yearBasis':'edited','yearNote':note,'note':'OCR 初稿，待人工校對',
      'source':{'name':'維基文庫（Commons 掃描）','url':'https://commons.wikimedia.org/wiki/File:%E9%AD%AF%E8%BF%85%E5%85%A8%E9%9B%8620_(1948).pdf','note':f'掃描第 {pages} 頁，OCR 初稿'}})
add(2,'魯迅譯著書目續編','shumu',1936,'列魯迅生前譯著書目至1936年，一九三八年版附錄；統繫於1936年','657–666')
add(3,'魯迅先生的名·號·筆名錄','mingzi',1936,'一九三八年版附錄，年份依魯迅卒年繫','667–668')
add(4,'魯迅全集編校後記（許廣平）','houji',1936,'實撰於1938年，超出本站年份範圍，暫繫1936（卒年）','669–686')
json.dump(colls,open(f'{R}/data/collections.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
json.dump(works,open(f'{R}/data/works.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print('ok',len(works))
