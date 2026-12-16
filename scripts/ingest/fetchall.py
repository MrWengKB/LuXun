import ws,toc,json
names="吶喊 墳 野艸 熱風 彷徨 朝花夕拾 故事新編 華蓋集 華蓋集續編 華蓋集續編補編 而已集 三閒集 二心集 偽自由書 南腔北調集 准風月談 花邊文學 且介亭雜文 且介亭雜文附集 且介亭雜文二集 且介亭雜文末編 兩地書 集外集 集外集拾遺 集外集拾遺補編 會稽郡故書雜集 古小說鉤沈 嵇康集 中國小說史略 漢文學史綱要 古籍序跋集 譯文序跋集 魯迅詩集 小說舊聞鈔".split()
seen=set();todo=[]
for n in names:
    ws.get(n,'render')
    for s,t,d in toc.links(n)[0]:
        if t not in seen and t not in names: seen.add(t);todo.append(t)
todo+= ['魏晋风度及文章与药及酒之关系','致國務院國徽擬圖說明書 (民國元年8月)']
print(len(todo),flush=True)
for i,t in enumerate(todo):
    try: ws.get(t,'render')
    except Exception as e: print('ERR',t,e,flush=True)
    if i%50==0: print(i,flush=True)
print('DONE')
