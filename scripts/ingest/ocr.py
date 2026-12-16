import subprocess,json,os,time,urllib.parse,sys
fn='魯迅全集20_(1948).pdf'
q=urllib.parse.quote
def U(n,w=1920):
    return f'https://upload.wikimedia.org/wikipedia/commons/thumb/d/dc/{q(fn)}/page{n}-{w}px-{q(fn)}.jpg'
def ocr(n):
    p=f'/tmp/scan/ocr{n}.txt'
    if os.path.exists(p): return open(p,encoding='utf-8').read()
    for i in range(5):
        r=subprocess.run(['curl','-s','-m','120','-A','luxun-site-builder/1.0','-G','https://ocr.wmcloud.org/api.php','--data-urlencode','engine=google','--data-urlencode','langs[]=zh-Hant','--data-urlencode','image='+U(n)],capture_output=True)
        try:
            t=json.loads(r.stdout.decode())['text']; open(p,'w',encoding='utf-8').write(t); return t
        except Exception as e:
            time.sleep(4*(i+1))
    print('FAIL',n,r.stdout[:100]); return ''
if __name__=='__main__':
    a,b=int(sys.argv[1]),int(sys.argv[2])
    for n in range(a,b+1):
        ocr(n); time.sleep(1.2)
    print('done',a,b)
