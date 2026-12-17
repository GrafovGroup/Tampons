#!/usr/bin/env python3
"""Read-only live reference collection. Requires Chrome and Python Playwright.
Run with --live --output NEW_DIRECTORY to keep dated originals intact.
No live access is needed to build or browse the reconstructed site.
"""
import argparse
import asyncio
import hashlib
import json
import re
import time
from pathlib import Path
from urllib.parse import urlsplit
from datetime import datetime, timezone
from xml.etree import ElementTree

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://tampons.ca'
VIEWPORTS = {'desktop': (1440,900), 'mobile': (390,844)}
OPTIONS = dict(locale='en-CA', timezone_id='America/Toronto', device_scale_factor=1,
               reduced_motion='reduce', service_workers='block')
SCREENSHOT = dict(animations='disabled', caret='hide', timeout=20000)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')

def dump(path, obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=1)+'\n',encoding='utf-8')

def context_options(view):
    width,height=VIEWPORTS[view]
    return dict(OPTIONS,viewport=dict(width=width,height=height),is_mobile=view=='mobile',has_touch=view=='mobile')

async def settle(page):
    await page.evaluate("""async () => {
      await document.fonts.ready;
      const frame=()=>new Promise(r=>requestAnimationFrame(r));
      if(document.querySelector('img[loading=lazy], [data-reveal]:not([data-shown])')){
        for(let y=0; y<document.documentElement.scrollHeight; y+=Math.floor(innerHeight*.8)){
          scrollTo({top:y,behavior:'instant'}); await frame();
        }
      }
      scrollTo({top:0,behavior:'instant'});
      await frame(); await frame();
      await Promise.all([...document.images].map(e=>e.decode().catch(()=>{})));
      await document.fonts.ready;
    }""")
    await page.wait_for_timeout(220)

MEASURE = """() => {
 const root=document.documentElement;
 const round=x=>Math.round(x*100)/100;
 const rect=e=>{const b=e.getBoundingClientRect();return [b.x,b.y,b.width,b.height].map(round)};
 const style=e=>{const s=getComputedStyle(e);
   return {box:rect(e),font:s.fontFamily,size:s.fontSize,weight:s.fontWeight,line:s.lineHeight,
     spacing:s.letterSpacing,color:s.color,background:s.backgroundColor,
     padding:s.padding,margin:s.margin,gap:s.gap,display:s.display,position:s.position,
     radius:s.borderRadius,columns:s.gridTemplateColumns,maxWidth:s.maxWidth}};
 const samples={};
 for(const sel of ['header','.header-row','.desktop-nav','.nav-burger','header .pill-cta','main','main section','h1','h2','h3','main p','main .pill-cta','main .kicker-sm','main .label-mono','main .f-display','main ul','main a','main article','main table','main form','main input','main select','main textarea','[data-tile]','[data-acc-group]','[data-step]','[data-scrub]','footer']){
   const e=document.querySelector(sel); if(e) samples[sel]=style(e);
 }
 return {lang:root.lang,title:document.title,document:[root.scrollWidth,root.scrollHeight],
   samples,sections:[...document.querySelectorAll('main section')].map(el=>[el.querySelector('h1,h2')?.innerText||'',rect(el),getComputedStyle(el).backgroundColor]),
   links:[...new Set([...document.links].map(e=>e.getAttribute('href')))],
   controls:[...document.querySelectorAll('main button')].map(e=>e.textContent),
   fonts:[...document.fonts].filter(f=>f.status==='loaded').map(f=>[f.family,f.weight,f.style]),
   currentImages:[...document.images].map(e=>[e.currentSrc,e.naturalWidth,e.naturalHeight]),
   reveal:[document.querySelectorAll('[data-reveal]').length,document.querySelectorAll('[data-reveal][data-shown]').length],
   breakpoints:[...new Set([...document.styleSheets].flatMap(s=>[...s.cssRules].filter(r=>r instanceof CSSMediaRule).map(r=>r.conditionText)))],
   unrevealed:[...document.querySelectorAll('main *')].filter(e=>e.clientHeight>40 && getComputedStyle(e).opacity==='0').map(e=>e.outerHTML.slice(0,70))};
}"""

class Capture:
    def __init__(self,base):
        self.ref=base/'reference'
        self.dom=base/'archive/rendered'
        self.assets={}
        self.guard=asyncio.Lock()
        self.next_load=0

    async def load(self,context,view,path,version,states=False):
        url=BASE+path
        name='home' if path=='/' else path[1:].replace('/','__')
        error=path in ('/404','/fr/404','/blog/rss.xml')
        state='errors' if error else 'states' if states else 'pages'
        record=self.ref/'records'/state/view/(name+'.json')
        if record.exists():
            return
        page=await context.new_page()
        page.set_default_timeout(6000)
        requests={}
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)[:350]))
        async def route_request(route):
            req=route.request
            parsed=urlsplit(req.url)
            kind=req.resource_type
            decision='block'
            if req.method=='GET' and parsed.hostname=='tampons.ca' and parsed.scheme=='https':
                if req.url==url and kind=='document':
                    decision='document'
                elif parsed.path.startswith('/_next/static/') or parsed.path in ('/icon.svg','/favicon.ico','/apple-touch-icon.png') or kind in ('image','font','stylesheet'):
                    decision='asset'
            # Omit framework-generated cache keys for route prefetched requests.
            key=req.url if decision!='block' or parsed.hostname in ('app.wtf.ca','uhnwi.ai') else req.url.split('?')[0]
            requests[(kind,key)]=[decision,req.method,kind,key]
            if decision=='block':
                await route.abort('blockedbyclient')
            elif decision=='document':
                await route.continue_()
            else:
                if req.url not in self.assets:
                    self.assets[req.url]=asyncio.create_task(self.fetch_asset(route))
                data,typ=await self.assets[req.url]
                await route.fulfill(status=200,body=data,content_type=typ)
        try:
            await page.route('**/*',route_request)
            async with self.guard:
                await asyncio.sleep(max(0,self.next_load-time.monotonic()))
                self.next_load=time.monotonic()+.36
            response=await page.goto(url,wait_until='load',timeout=25000)
            if response.status!=(404 if error else 200) or page.url!=url:
                raise RuntimeError((url,response.status,page.url))
            metadata={'url':url,'view':view,'browser':version,'at':now(),'responseSha256':sha(await response.body())}
            await settle(page)
            metadata.update(await page.evaluate(MEASURE))
            if error:
                metadata['status']=404
                metadata['bodyText']=await page.locator('body').inner_text()
            else:
                assert await page.locator('main,footer').count()>=2
            if states:
                from visual_states import capture_states
                metadata['states']=await capture_states(page,self.ref,name,view,path)
            else:
                dest=self.ref/state/view/(name+'.png')
                dest.parent.mkdir(parents=True,exist_ok=True)
                data=await page.screenshot(path=dest,full_page=True,**SCREENSHOT)
                metadata.update(file=dest.relative_to(self.ref).as_posix(),screenshotSha256=sha(data))
                if view=='desktop':
                    dom=self.ref/'errors/dom'/(name+'.html') if error else self.dom/path.lstrip('/')/'index.html'
                    dom.parent.mkdir(parents=True,exist_ok=True)
                    body=(await page.content()).encode('utf8')
                    dom.write_bytes(body)
                    metadata['renderedSha256']=sha(body)
            metadata.update(requests=sorted(requests.values()),errors=errors)
            dump(record,metadata)
            print(now(),state,view,path,metadata['document'],errors,flush=True)
        finally:
            await page.close()

    async def fetch_asset(self,route):
        for delay in (0,1,3):
            if delay:
                await asyncio.sleep(delay)
            response=await route.fetch(max_redirects=0,timeout=20000)
            if response.status!=200:
                continue
            data=await response.body()
            typ=response.headers['content-type']
            summary=dict(url=route.request.url,at=now(),status=response.status,contentType=typ,sha256=sha(data),bytes=len(data))
            evidence=self.ref/'assets'/(sha(route.request.url.encode())+'.json')
            if evidence.exists():
                if json.loads(evidence.read_text())['sha256']!=summary['sha256']:
                    raise RuntimeError(f"Previously captured asset changed: {summary['url']}")
            else:
                dump(evidence,summary)
            return data,typ
        raise RuntimeError(route.request.url)

    async def run(self,paths,states):
        async with async_playwright() as pw:
            browser=await pw.chromium.launch(channel='chrome',headless=True)
            queue=asyncio.Queue()
            for path in paths:
                for view in VIEWPORTS:
                    queue.put_nowait((view,path))
            failures=[]
            async def worker():
                while not queue.empty():
                    view,path=queue.get_nowait()
                    for delay in (0,4,12):
                        options=context_options(view)
                        if states:
                            options['reduced_motion']='no-preference'
                        context=await browser.new_context(**options)
                        try:
                            if delay: await asyncio.sleep(delay)
                            await self.load(context,view,path,browser.version,states)
                            break
                        except Exception as e:
                            print('RETRY',view,path,repr(e),flush=True)
                        finally:
                            await context.close()
                    else:
                        failures.append((view,path))
            await asyncio.gather(*[worker() for _ in range(3)])
            await browser.close()
        if failures: raise RuntimeError(failures)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--sitemap',type=Path,default=ROOT/'archive/original/sitemap.xml')
    parser.add_argument('--states',action='store_true')
    parser.add_argument('--errors',action='store_true')
    parser.add_argument('--paths',nargs='+')
    args=parser.parse_args()
    if args.paths:
        paths=args.paths
    elif args.errors:
        paths=['/404','/fr/404','/blog/rss.xml']
    elif args.states:
        paths=['/','/fr','/get-a-quote','/fr/demander-une-soumission','/contact','/fr/contact',
               '/products/dispenser-units','/fr/produits/dispenser-units',
               '/blog/how-often-should-sanitary-bins-be-serviced',
               '/fr/blogue/how-often-should-sanitary-bins-be-serviced']
    else:
        locs=[el.text for el in ElementTree.parse(args.sitemap).findall('.//{*}loc')]
        assert locs and all(url.startswith(BASE+'/') for url in locs)
        paths=[urlsplit(url).path for url in locs]
    assert all(re.fullmatch(r'/[a-z0-9/-]*',p) or p=='/blog/rss.xml' for p in paths)
    asyncio.run(Capture(args.output).run(paths,args.states))

if __name__=='__main__':
    main()
