"""附錄《魯迅全集編校後記》（許廣平）：據 Commons 掃描第 669–686 頁對照原圖校錄；正文見 houji.txt。"""
import html,re
R='/home/user/luxun'
e=lambda t:html.escape(t,quote=False)
src=open(f'{R}/scripts/ingest/houji.txt',encoding='utf-8').read().split('\n')
NOTE='<p class="draft-note">本篇據一九三八年版第二十卷掃描頁（Commons《魯迅全集20 (1948).pdf》第 669–686 頁）對照原圖校錄，標點依原書（『』為原書引號），舊式用字（于、祇、册等）照錄。有疑處以〔？〕標明，待再校。原書第一個目錄的表格與括弧分組（見下）已改為表格。</p>\n'
def tbl1():
    # 其一：手定著述目錄之一（每行下數字為字數）。原書分三組，每組一括弧，括弧下有總字數。
    g=[('第一組（組名見原書括弧，疑為「人海雜言」〔？〕）',[('墳',300),('野草',100),('呐喊',250)],'二六・〇〇〇〇萬'),
       ('第二組',[('彷徨',250),('故事新編',130),('朝華夕拾',140),('熱風',120)],'二五・五〇〇〇萬'),
       ('第三組',[('華蓋集',190),('華蓋集續編',263),('而已集',215)],'二五・〇〇〇〇萬')]
    return g
def table(rows,head):
    s=f'<table class="names"><thead><tr><th colspan="3">{e(head)}</th></tr></thead><tbody>\n'
    for a,b,c in rows: s+=f'<tr><th>{e(a)}</th><td>{e(b)}</td><td>{e(c)}</td></tr>\n'
    return s+'</tbody></table>\n'
T1=[('1',"墳 300　野草 100　呐喊 250",'共 26.0000 萬〔原作「二六・〇〇〇〇萬」〕'),
('2',"彷徨 250　故事新編 130　朝華夕拾 140　熱風 120",'共 25.5000'),
('3',"華蓋集 190　華蓋集續編 263〔另一表作 260〕　而已集 215",'共 25.0000'),
('4',"三閒集 210　二心集 304　南腔北調集 251",'共 28.0000'),
('5',"僞自由書 218　准風月談 265　集外集 160",'共 24.0000'),
('6',"花邊文學　且介亭雜文　且介亭雜文二集",'（無數字）'),
('7',"中國小說史略 372　古小說鈎沈上",''),
('8',"古小說鈎沈下",''),
('9',"唐宋傳奇集 460　小說舊聞鈔 160",''),
('10',"兩地書",'7–10 共 23.0000')]
T2=[('一',"墳 300　呐喊 250",''),('二',"彷徨 250　野草 100　朝華夕拾 140　故事新編 130",''),('三',"熱風 120　華蓋集 190　華蓋集續編 260",''),
('四',"而已集 215　三閒集 210　二心集 304",''),('五',"南腔北調集 250　僞自由書 218　准風月談 265",''),
('六',"花邊文學　且介亭雜文　且介亭雜文二集",''),('七',"兩地書　集外集　集外集拾遺",''),('八',"中國小說史略 400　小說舊聞鈔 160",''),
('九',"古小說鈎沈",''),('十',"起信三書　唐宋傳奇集",'')]
out=NOTE
inlist=False;inletter=False
for ln in src:
    if not ln.strip(): continue
    if ln.startswith('@@h2 '): out+=f'<h3>{e(ln[5:])}</h3>\n'
    elif ln.startswith('@@h3 '): out+=f'<h3 class="sub">{e(ln[5:])}</h3>\n'
    elif ln.startswith('@@h4 '): out+=f'<h4>{e(ln[5:])}</h4>\n'
    elif ln.startswith('@@c '): out+=f'<p class="centre"><b>{e(ln[4:])}</b></p>\n'
    elif ln=='@@tbl1':
        out+=table(T1,'表一：每行下數字為字數（單位未明，原書註：「第一書目每行下數字，則表字數」）；10 組，括弧組名原書作「人海雜言」〔？〕「荊天叢艸」〔？〕「說林偶得」')
        out+='<p class="centre"><b>〔其二〕</b></p>\n'
        out+=table(T2,'表二：每書名下數字為頁數（原書註：「每書名下數字，是表書的頁數」；另有「起信三書」「古小說鈎沈」無數字）')
        out+='<p class="draft-note">校記：原書兩表為豎排括弧與數字欄位，無法逐字還原版式，已按組別與次序改為表格；「其二」之標記在原書位於兩表之間，原圖版面順序為：其一右半（1–3 組）、左半（4–10 組及總字數）、〔其二〕、其二表（一至四，續五至十）。數字有單字辨識疑處（如 263／265）。</p>\n'
    elif ln=='@@list': inlist=True; out+='<ul class="rules">\n'
    elif ln=='@@endlist': inlist=False; out+='</ul>\n'
    elif ln=='@@letter': inletter=True; out+='<blockquote class="letter">\n'
    elif ln=='@@endletter': inletter=False; out+='</blockquote>\n'
    elif ln.startswith('@@sign '): out+=f'<p class="sign">{e(ln[7:])}</p>\n'
    elif ln.startswith('@@date '): out+=f'<p class="sign">{e(ln[7:])}</p>\n'
    elif inlist: out+=f'<li>{e(ln)}</li>\n'
    else: out+=f'<p>{e(ln)}</p>\n'
open(f'{R}/data/texts/fulu/fulu-004.html','w',encoding='utf-8').write(out)
print(len(out))
