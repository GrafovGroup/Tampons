"""Independent read-only comparison from the captured URL inventory, using curl."""
import concurrent.futures, csv, datetime, hashlib, json, subprocess, sys, tempfile, threading, time
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parents[1]
lock=threading.Lock()
def check(r):
    url=r['url']
    u=urlsplit(url)
    assert u.hostname in ('tampons.ca','www.tampons.ca','app.wtf.ca','uhnwi.ai') and u.scheme in ('http','https')
    assert not u.path.startswith('/api/')
    with tempfile.TemporaryDirectory() as d:
        h=Path(d)/'head'
        cmd=['curl','-q','-sS','--max-time','35','-D',str(h),'--compressed']
        if r['mode']=='rsc':cmd+=['-H','RSC: 1']
        for i in range(3):
            with lock: time.sleep(.195)
            when=datetime.datetime.now(datetime.timezone.utc).isoformat()
            result=subprocess.run(cmd+[url],stdout=subprocess.PIPE)
            if result.returncode==0:
                headers=h.read_text('latin1').strip().split('\n\n')[-1].splitlines()
                status=int(headers[0].split()[1])
                if status<500 and status!=429:break
            time.sleep(5*(i+1))
        result.check_returncode()
        loc=next((s.split(':',1)[-1].strip() for s in headers if s.lower().startswith('location:')),'')
        data=result.stdout; sha=hashlib.sha256(data).hexdigest()
        same=sha==r['sha256'] and r['status']==status and r['headers'].get('location','')==loc
        if not same:
            print('review',url,flush=True)
            changes=target.parent/(target.stem+'-changes')
            changes.mkdir(exist_ok=True)
            (changes/sha).write_bytes(data)
        return [r['mode'],url,when,status,loc,len(data),sha,'identical' if same else 'review']
if __name__=='__main__':
    target=Path(sys.argv[1])
    rows=list(map(json.loads,(ROOT/'archive/responses.jsonl').read_text().splitlines()))
    if '--reverse' in sys.argv:rows.reverse()
    with target.open('x',newline='') as f, concurrent.futures.ThreadPoolExecutor(3) as pool:
        w=csv.writer(f);w.writerow(['mode','url','utc','status','location','bytes','sha256','comparison'])
        for i,x in enumerate(pool.map(check,rows)):
            w.writerow(x)
            if i%50==0:f.flush()
    print('Finished',len(rows))
