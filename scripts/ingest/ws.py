import os,sys,time,hashlib,subprocess,urllib.parse
C='/tmp/ws'
def get(title,action='raw'):
    k=os.path.join(C,action+'_'+hashlib.md5(title.encode()).hexdigest())
    if os.path.exists(k): return open(k,encoding='utf-8').read()
    u='https://zh.wikisource.org/w/index.php?title=%s&action=%s'%(urllib.parse.quote(title.replace(' ','_')),action)
    for i in range(6):
        time.sleep(0.7)
        r=subprocess.run(['curl','-s','-m','60','-A','luxun-site-builder/1.0','-w','\n%{http_code}',u],capture_output=True)
        b=r.stdout.decode('utf-8','replace'); body,code=b.rsplit('\n',1)
        if code=='200':
            open(k,'w',encoding='utf-8').write(body); return body
        if code=='404': open(k,'w').write(''); return ''
        time.sleep(3*(i+1))
    raise Exception('fail '+title+code)
if __name__=='__main__':
    print(get(sys.argv[1],*(sys.argv[2:3])))
