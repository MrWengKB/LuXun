import pickle,re,json,os,collections,glob
import mk,mxfacts,mxx,extract
from mk import *
colls,works,rep=pickle.load(open('/tmp/mk.pkl','rb'))
rep['mxfix']=[];rep['mxdoubt']=[]
def apply_facts(w,pub,wr):
    """以 marxists.org 注釋中的『最初發表／作於』日期事實校正（只取日期）"""
    cur=w['year']
    sig=(w.get('written') or {}).get('date')
    if w['yearBasis']=='written' and sig and len(sig)==10 and 'yearNote' not in w:
        # 有完整署名日期：只檢查是否矛盾
        y=pub or wr
        if y and int(y[:4])<int(sig[:4]): rep['mxdoubt'].append((w['id'],w['title'],f'署{sig} 但注釋刊於{y}'))
        return
    pass
for cid in mxfacts.FOLD:
    F=mxfacts.folder(cid)
    for w in works:
        if w['collection']!=cid: continue
        r=F.get(mxfacts.n(w['title']))
        if not r: continue
        _,pub,wr=r
        if w['yearBasis']=='written' and 'yearNote' not in w:
            y=pub or wr
            if y and int(y[:4])<w['year']: rep['mxdoubt'].append((w['id'],w['title'],f"我 {w['year']} 注釋刊於{y}"))
            continue
        if w['yearBasis'] in('estimated','edited') or 'yearNote' in w or w['yearBasis']=='heading' and False:
            sd=(w.get('written') or {}).get('date')
            if wr:
                new=int(wr[:4]); basis='written'; w['written']={'date':wr,'calendar':'solar','source':'據注釋所記作文日期'}
            elif pub:
                py=int(pub[:4]); new=py
                if sd and len(sd)==10:
                    md=sd[4:]; 
                    if len(pub)==10 and md>pub[4:]: new=py-1
                    elif len(pub)==7 and md[:3]>pub[4:]: new=py-1
                    w['written']={'date':f'{new:04d}'+md,'calendar':'solar','source':'文末署月日，年據首次發表時間推定'}; basis='written'
                else: basis='published'
                w['published']={'date':pub,'source':'據注釋所記首次發表日期'}
            else: continue
            if new!=w['year']: rep['mxfix'].append((w['id'],w['title'],w['year'],'->',new))
            w['year']=new; w['yearBasis']=basis; w.pop('yearNote',None)
pickle.dump((colls,works,rep),open('/tmp/mk3.pkl','wb'))
print(collections.Counter(w['yearBasis'] for w in works),len(rep['mxfix']),len(rep['mxdoubt']))
for x in rep['mxdoubt']: print(x)
