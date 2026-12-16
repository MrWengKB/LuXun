import subprocess,re,time,os,sys
B='https://www.marxists.org/chinese/reference-books/luxun/'
def get(path):
    p='/tmp/mx/'+path.replace('/','_')
    if os.path.exists(p): return open(p,encoding='utf-8').read()
    for i in range(5):
        r=subprocess.run(['curl','-s','-m','40','-A','luxun-site-builder/1.0','-w','\n%{http_code}',B+path],capture_output=True)
        body,code=r.stdout.rsplit(b'\n',1)
        if code==b'200':
            t=body.decode('gb18030','replace'); open(p,'w',encoding='utf-8').write(t); return t
        time.sleep(3)
    print('FAIL',path); return ''
for d in sys.argv[1:]:
    idx=get(d+'/000.htm')
    files=re.findall(r'<a href="(\d+\.htm)">',idx)
    print(d,len(files),flush=True)
    for f in files: get(d+'/'+f); time.sleep(0.2)
print('DONE')
