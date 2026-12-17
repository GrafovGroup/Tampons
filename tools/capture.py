"""Read-only Tampons.ca public capture. Never writes inside an existing capture."""
import argparse, concurrent.futures, datetime, hashlib, html, json, re, sys, threading, time
from collections import Counter,defaultdict
from pathlib import Path
from urllib.parse import urljoin,urlsplit,urlunsplit,parse_qs,unquote
from xml.etree import ElementTree
import requests
from bs4 import BeautifulSoup

BASE='https://tampons.ca'
THIRD=['https://app.wtf.ca/hm.js?p=tampons','https://app.wtf.ca/hm-record.js','https://uhnwi.ai/xp.js']
HOSTS={'tampons.ca','www.tampons.ca'}
SAFE=('content-type','content-language','cache-control','etag','last-modified','location','vary','x-robots-tag','link','content-security-policy','referrer-policy','x-content-type-options')
def digest(b):return hashlib.sha256(b).hexdigest()
def save(p,b):
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists() and p.read_bytes()!=b:raise ValueError('Collision: '+str(p))
    if not p.exists():
        with p.open('xb') as f:f.write(b)
def dump(data):return (json.dumps(data,ensure_ascii=False,sort_keys=True)+'\n').encode()
thread=threading.local()
lock=threading.Lock()
def get(key):
    mode,url=key
    u=urlsplit(url)
    if u.hostname not in HOSTS and url not in THIRD:raise ValueError(url)
    if not hasattr(thread,'s'):thread.s=requests.Session()
    headers={'Accept-Encoding':'identity','User-Agent':'Mozilla/5.0 (compatible; Tampons.ca public archive)'}
    if mode=='rsc':headers['RSC']='1'
    for attempt in range(4):
        with lock:time.sleep(.18)
        thread.s.cookies.clear()
        try:
            when=datetime.datetime.now(datetime.timezone.utc).isoformat()
            r=thread.s.get(url,headers=headers,allow_redirects=False,timeout=(10,35))
            if r.status_code==429 or r.status_code>=500:
                time.sleep(max(int(r.headers.get('Retry-After','0')),3**(attempt+1)))
                if attempt<3:continue
            b=r.content
            return {'url':url,'mode':mode,'retrieved':when,'status':r.status_code,'headers':{k:r.headers[k] for k in SAFE if k in r.headers},'mime':r.headers.get('content-type','').split(';')[0],'bytes':len(b),'sha256':digest(b)},b
        except requests.RequestException:
            if attempt==3:raise
            time.sleep(3**(attempt+1))
def classify(row):
    u=urlsplit(row['url']);m=row['mime']
    if row['mode']=='rsc':return 'rsc'
    if u.hostname not in HOSTS:return 'integration'
    if 300<=row['status']<400:return 'redirect'
    if row['status']>=400:return 'error'
    if m=='text/html':return 'page'
    if m.startswith('image/'):return 'variant' if u.query else 'image'
    if 'javascript' in m:return 'script'
    if 'font' in m or u.path.endswith(('.woff','.woff2','.ttf')):return 'font'
    if m=='text/css':return 'style'
    if u.path in ('/robots.txt','/sitemap.xml','/llms.txt','/llms-full.txt'):return 'discovery'
    return 'file'
def assign(row):
    u=urlsplit(row['url']);kind=classify(row); name=u.path.strip('/')
    if re.search(r'[^a-zA-Z0-9/_.-]',name) or '..' in name.split('/'):raise ValueError(name)
    key=digest(row['url'].encode())[:16]
    if kind=='rsc':return ('rsc/'+name+'/index.txt').replace('//','/')
    if kind=='integration':return 'third-party/'+u.hostname+'/'+Path(name).name
    if kind=='redirect':return 'redirects/'+row['sha256']+'.body'
    if kind=='error':return 'errors/'+row['sha256']+'.html'
    if u.query or u.hostname!='tampons.ca' or u.scheme!='https' or (name and u.path.endswith('/')):return 'alternates/'+key+('.html' if kind=='page' else '.'+row['mime'].split('/')[-1])
    if kind=='page':return ('original/'+name+'/index.html').replace('//','/')
    return 'original/'+name
def harvest(row,b,add):
    url=row['url'];kind=row['kind']
    def ref(link,via):
        if not link or link.startswith(('#','data:','javascript:','blob:')):return
        full=urljoin(url,html.unescape(link)).split('#')[0]
        add(full,url+' '+via)
        q=parse_qs(urlsplit(full).query)
        if '/_next/image?' in full and q.get('url'):ref(q['url'][0],'image source')
    if kind=='redirect':ref(row['headers']['location'],'Location');return
    if kind=='discovery' and 'xml' in row['mime']:
        for loc in ElementTree.fromstring(b).findall('.//{*}loc'):ref(loc.text,'loc')
    if kind=='discovery' and url.endswith('robots.txt'):
        for m in re.findall('(?im)^sitemap: (.+)',b.decode()):ref(m.strip(),'robots')
    if kind not in ('page','style','rsc','script','error'):return
    t=b.decode('utf8','replace')
    if kind in ('page','error'):
        soup=BeautifulSoup(t,'lxml')
        row['language']=soup.html.get('lang','') if soup.html else ''
        row['title']=soup.title.get_text() if soup.title else ''
        for block in soup.find_all('script',type='application/ld+json'):
            for link in re.findall(r'https://tampons[.]ca(?:/[-a-zA-Z0-9_./]*)?',block.get_text()):ref(link,'JSON-LD')
        for tag in soup.find_all(True):
            for att in ('src','href','poster','data-src','data-lazy-src','xlink:href'):
                if att in tag.attrs:ref(tag[att],tag.name+'@'+att)
            for att in ('srcset','imagesrcset','data-srcset'):
                for item in tag.get(att,'').split(','):
                    if item.strip():ref(item.split()[0],tag.name+'@'+att)
            if tag.name=='meta' and re.search('image|video|audio',tag.get('name','')+tag.get('property','')):ref(tag.get('content'),'meta')
    if kind in ('page','style','error'):
        for m in re.findall(r'url\(\s*["\x27]?([^)"\x27\s]+)',t):ref(m,'css')
    for path in re.findall(r'["\x27\s(]((?:https://tampons.ca)?/(?:_next/static/|images/)?[A-Za-z0-9_./-]+\.(?:webp|avif|jpe?g|gif|png|ico|svg|js|css|woff2?|ttf|mp4|webm|pdf|json|xml|txt))(?:["\x27\s)]|$)',t.replace('\\','')):
        ref(path,'embedded')
def crawl(root):
    cache={};sources=defaultdict(set);externals=defaultdict(set)
    def add(url,src,mode='get'):
        u=urlsplit(url)
        if u.hostname not in HOSTS and url not in THIRD:
            externals[url].add(src);return
        if u.scheme not in ('https','http') or u.username or u.password or re.search(r'/(?:api|auth|admin|login|logout|checkout|submit|delete|unsubscribe)(?:/|$)',u.path,re.I) or re.search(r'token=|key=|auth=|password=',u.query,re.I):raise ValueError('Review route before proceeding')
        url=urlunsplit((u.scheme,u.netloc,u.path or '/',u.query,''))
        sources[mode,url].add(src)
    def run():
        while True:
            keys=[k for k in sources if k not in cache]
            if not keys:return
            if len(cache)+len(keys)>5000:raise ValueError('Review breadth')
            print(len(keys),'queued',len(cache),'processed',flush=True)
            def fetch(k):
                marker=root/'.progress'/(digest(str(k).encode())+'.json')
                if marker.exists():
                    row=json.loads(marker.read_text());b=(root/row['file']).read_bytes()
                    assert digest(b)==row['sha256']
                else:
                    row,b=get(k);row['kind']=classify(row);row['file']=assign(row)
                    save(root/row['file'],b);save(marker,dump(row))
                return k,row,b
            with concurrent.futures.ThreadPoolExecutor(3) as pool:
                for k,row,b in pool.map(fetch,keys):
                    cache[k]=row
                    if row['status']!=200 and row['status']!=308:print(row['status'],k,flush=True)
                    harvest(row,b,add)
    for name in ['robots.txt','sitemap.xml','','llms.txt','get-a-quote','fr','fr/demander-une-soumission','faq','about']:
        add(BASE+'/'+name,'discovery seed')
    add(THIRD[1],THIRD[0]+' lazy dependency')
    run()
    for name in ['llms-full.txt' ,'sitemap_index.xml','sitemap-index.xml','sitemap.txt','rss.xml','feed.xml','feed','blog/rss.xml','manifest.json','site.webmanifest','manifest.webmanifest','en','index.html','fr/index.html','404','fr/404','contact-us','quote','fr/quote','locations','fr/products','fr/blog','fr/service-areas','fr/get-a-quote','fr/guides/','fr/robots.txt','fr/sitemap.xml','fr/llms.txt']:
        add(BASE+'/'+name,'common discovery or alternate URL check')
    build=re.search(rb'<!--([a-zA-Z0-9_-]+)-->',(root/'original/index.html').read_bytes())[1].decode()
    for item in ('_buildManifest.js','_ssgManifest.js'):
        add(BASE+'/_next/static/'+build+'/'+item,'Next public browser manifest check')
    for host in ('http://tampons.ca' ,'http://www.tampons.ca','https://www.tampons.ca'):
        for path in ('/','/fr','/services','/fr/contact','/robots.txt','/sitemap.xml'):add(host+path,'protocol and host sample')
    for (mode,url),row in list(cache.items()):
        if row['kind']=='page' and url.startswith(BASE) and not urlsplit(url).query:
            add(url,'browser component representation','rsc')
            if not url.endswith('/'):add(url+'/','trailing slash test')
    run()
    for k,row in cache.items():
        row['sources']=sorted(sources[k]);item=row;seen=set()
        while item['kind']=='redirect' and item['url'] not in seen:
            seen.add(item['url']);item=cache[('get',urljoin(item['url'],item['headers']['location']))]
        row['final_url']=item['url'];row['final_status']=item['status']
    save(root/'responses.jsonl',b''.join(dump(r) for k,r in sorted(cache.items())))
    save(root/'external-links.json',dump({k:sorted(v) for k,v in externals.items()}))
    print(Counter(r['kind'] for r in cache.values()))
if __name__=='__main__':
    arg=argparse.ArgumentParser(description=__doc__);arg.add_argument('archive',type=Path)
    args=arg.parse_args()
    if (args.archive/'responses.jsonl').exists():sys.exit('Use a new directory')
    crawl(args.archive)
