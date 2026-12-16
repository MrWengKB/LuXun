import ws,re,json
def strip(s):
    while True:
        n=re.sub(r'\{\{[^{}]*\}\}','',s)
        if n==s: return n
        s=n
def links(title):
    t=strip(ws.get(title))
    t=re.sub(r'<!--.*?-->','',t,flags=re.S)
    out=[];sec='';odd=[]
    for line in t.split('\n'):
        m=re.match(r'^=+\s*(.*?)\s*=+\s*$',line)
        if m: sec=m.group(1); continue
        ls=list(re.finditer(r'\[\[([^\]\|#]+)(?:#[^\]\|]*)?(?:\|([^\]]*))?\]\]',line))
        if not line.lstrip().startswith(('*','#')):
            if ls: odd.append(line[:80])
            continue
        if not ls: continue
        m=ls[0]
        tgt,disp=m.group(1).strip(),(m.group(2) or m.group(1)).strip()
        if re.match(r'(Category|分[类類]|File|文件|w:)',tgt,re.I): continue
        if tgt.startswith('/'): tgt=title+tgt
        if tgt.startswith('#'): continue
        rest=line[m.end():]; rest=re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]',r'\1',rest); rest=re.sub(r'<[^>]*>','',rest).strip(' \t\u3000'); out.append((sec,tgt.replace('_',' '),disp,rest))
    return out,odd
if __name__=='__main__':
    import sys
    o,odd=links(sys.argv[1])
    for x in o: print(x)
    print('ODD',odd)
