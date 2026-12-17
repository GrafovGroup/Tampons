"""Independent parity and HTTP audit. No calls outside the ephemeral loopback server."""
import argparse,csv,hashlib,http.client,json,re,threading
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit,urljoin
from bs4 import BeautifulSoup
from preview import server

ROOT=Path(__file__).resolve().parents[1]
BASE='https://tampons.ca'
def digest(b):return hashlib.sha256(b).hexdigest()
def clean(s):return ''.join(s.split())
def content(s):
    meta=[dict(t.attrs) for t in s.select('meta') if not t.get('http-equiv')]
    links=[dict(t.attrs) for t in s.select('link') if not t.get('href','').startswith('/local/') and t.get('as')!='script']
    return {'language':s.html['lang'],'title':s.title.get_text(),'metadata':meta,'link_tags':links,
            'body':clean(s.body.get_text()),'headings':[clean(t.get_text()) for t in s.select('h1,h2,h3,h4,h5,h6')],
            'anchors':[(t.get('href'),clean(t.get_text())) for t in s.select('a')],
            'images':[dict(t.attrs) for t in s.select('img')],
            'controls':[(t.name,t.get('name'),t.get('type'),t.get('min'),t.has_attr('required'),t.get('value'),t.has_attr('checked'),t.get('placeholder')) for t in s.select('input,select,textarea,option')],
            'schema':[json.loads(t.string) for t in s.select('script[type="application/ld+json"]')]}
def check(site,out):
    a=ROOT/'archive';pages=json.loads((a/'content/page-index.json').read_text())
    captures=list(map(json.loads,(a/'responses.jsonl').read_text().splitlines()))
    errors=[];counts=Counter();records=[];targets={};hrefs=[]
    def require(value,*reason):
        if not value:errors.append(reason)
    files={f.relative_to(site).as_posix():f for f in site.rglob('*') if f.is_file()}
    expected={p.lstrip('/')+'/index.html' if p!='/' else 'index.html' for p in pages}
    require(expected=={s for s in files if s.endswith('index.html')},'page paths')
    for path,info in pages.items():
        src=a/'original'/path[1:]/'index.html'
        original=content(BeautifulSoup(src.read_bytes().decode(),'lxml'))
        f=site/path[1:]/'index.html'
        html=f.read_text(encoding='utf-8');s=BeautifulSoup(html,'lxml')
        current=content(s)
        issues=[key for key in current if current[key]!=original[key]]
        require(not issues,path,'differences',issues)
        ids=[t['id'] for t in s.select('[id]')]
        require(len(set(ids))==len(ids),path,'duplicate ids')
        targets[path]=set(ids)
        hrefs.extend((path,h) for h,text in current['anchors'])
        exported=json.loads((a/'content'/info['json']).read_text())
        require(exported['source_sha256']==digest(src.read_bytes()) and current['title']==exported['title'] and (a/'content'/info['markdown']).stat().st_size>0,path,'content export')
        require(not s.select('script:not([src]):not([type="application/ld+json"]),form[action],iframe,object,embed,base') and not re.search(r'<[^>]*\son\w+=',html,re.I),path,'active inline code or action')
        for t in s.select('[src],link[rel=preload],link[rel=stylesheet],link[rel=icon],link[rel=apple-touch-icon]'):
            url=t.get('src') or t['href']
            require(url.startswith('/') and url[1:] in files,path,'missing or remote resource',url)
            counts['local_references']+=1
        records.append(dict(path=path,sha256=digest(html.encode()),original_sha256=exported['source_sha256'],characters=len(current['body']),anchors=len(current['anchors']),headings=len(current['headings']),metadata=len(current['metadata']),schema=len(current['schema']),controls=len(current['controls']),images=len(current['images']),differences=' '.join(issues)))
        counts['schema']+=len(current['schema']);counts['pages']+=1
    for path,h in hrefs:
        u=urlsplit(urljoin(BASE+path,h))
        if u.hostname!='tampons.ca':counts['external_links']+=1;continue
        require(u.path in targets and (not u.fragment or u.fragment in targets[u.path]),path,'unresolved link',h)
        counts['internal_links']+=1
        if u.fragment:counts['fragments']+=1
    for row in captures:
        if row['kind'] in ('style','font','image','discovery'):
            f=files[urlsplit(row['url']).path[1:]]
            require(digest(f.read_bytes())==row['sha256'],row['url'],'original asset bytes')
            counts['unchanged_files']+=1
    with server(site) as srv:
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        c=http.client.HTTPConnection('127.0.0.1',srv.server_port,timeout=10)
        def get(path,status,location=None,body=None):
            c.request('GET',path);res=c.getresponse();data=res.read()
            require(res.status==status,path,'HTTP',res.status,status)
            require(res.getheader('Location')==location,path,'Location',location)
            require(body is None or data==body,path,'response bytes')
            counts['http_'+str(status)]+=1
        for p,f in files.items():
            if p=='404.html':continue
            endpoint='/'+p
            if p.endswith('index.html'):endpoint=endpoint[:-11] or '/'
            get(endpoint,200,body=f.read_bytes())
        for row in captures:
            u=urlsplit(row['url'])
            if row['status']==308:get(u.path,308,row['headers']['location'])
            if row['status']==404:get(u.path,404,body=files['404.html'].read_bytes())
            if row['status']==301:
                # Compare the edge policy separately, without issuing production requests.
                result='https://'+(u.netloc if u.scheme=='http' else 'tampons.ca')+u.path
                require(result==row['headers']['location'],row['url'],'edge redirect')
                counts['host_rule_matches']+=1
        get('/get-a-quote/?source=local',308,'/get-a-quote?source=local')
        c.close();srv.shutdown()
    out.mkdir(parents=True,exist_ok=True)
    with (out/'parity.csv').open('w',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=records[0]);w.writeheader();w.writerows(records)
    result=dict(counts=counts,errors=errors)
    (out/'parity.json').write_text(json.dumps(result,indent=2)+'\n')
    print(counts,'errors',len(errors),errors[:5])
    if errors:raise SystemExit(1)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('site',type=Path);p.add_argument('out',type=Path)
    args=p.parse_args();check(args.site,args.out)
