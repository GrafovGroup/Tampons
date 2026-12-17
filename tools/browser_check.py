"""Compare the local export to live Chrome evidence. All outgoing traffic denied."""
import argparse, asyncio, csv, hashlib, json, sys, threading, traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image,ImageChops
from playwright.async_api import async_playwright
from visual import context_options, settle, SCREENSHOT, MEASURE
from preview import server

ROOT=Path(__file__).resolve().parents[1]
REF=ROOT/'reference'
def compare(raw,baseline):
    if raw==baseline.read_bytes():return 0,0
    with Image.open(BytesIO(raw)) as first, Image.open(baseline) as second:
        if first.size!=second.size:return -1,-1
        diff=ImageChops.difference(first.convert('RGB'),second.convert('RGB'))
        r,g,b=diff.split()
        hist=ImageChops.lighter(r,ImageChops.lighter(g,b)).histogram()
        return sum(hist[1:]),sum(hist[17:])

async def run(host,args):
    paths=list(json.loads((ROOT/'archive/content/page-index.json').read_text()))
    if args.pages:paths=args.pages
    if args.sample:paths=['/','/fr','/fr/services','/fr/produits/dispenser-units','/products/dispenser-units','/get-a-quote','/fr/demander-une-soumission','/contact','/fr/contact','/service-areas/toronto','/faq','/about','/blog','/blog/cost-of-sanitary-disposal-service-canada','/guides/sanitary-waste-disposal-guide','/fr/lois-equite-menstruelle/ontario','/fr/industries/offices']
    jobs=asyncio.Queue()
    for path in paths:
        for view in ('desktop','mobile'):jobs.put_nowait((view,path))
    records=[];blocked=[];failures=[];requests=set()
    async with async_playwright() as pw:
        browser=await pw.chromium.launch(channel='chrome',headless=True)
        version=browser.version
        async def guard(route):
            req=route.request
            if req.url.startswith(host+'/') and req.method=='GET':
                requests.add(req.url[len(host):]);await route.continue_()
            else:
                blocked.append([req.method,req.url]);await route.abort()
        async def worker():
            contexts={}
            for view in ('desktop','mobile'):
                ctx=await browser.new_context(**context_options(view))
                contexts[view]=ctx
                await ctx.route('**/*',guard)
            while not jobs.empty():
                view,path=jobs.get_nowait()
                key=path[1:].replace('/','__') or 'home'
                original=json.loads((REF/'records/pages'/view/(key+'.json')).read_bytes())
                errors=[]
                page=await contexts[view].new_page()
                page.on('pageerror',lambda e:errors.append('JS '+str(e)))
                page.on('console',lambda m:errors.append(m.text[:240]) if m.type=='error' else None)
                page.on('requestfailed',lambda req:errors.append('request '+req.url+' '+str(req.failure)))
                page.on('response',lambda r:errors.append('HTTP '+str(r.status)+' '+r.url) if r.status>=400 else None)
                try:
                    r=await page.goto(host+path,wait_until='load',timeout=35000)
                    assert r.status==200 and page.url==host+path
                    await settle(page)
                    live=await page.evaluate(MEASURE)
                    for selector,styles in original['samples'].items():
                        local=live['samples'].get(selector,{})
                        if any(styles[k]!=local.get(k) for k in ('font','weight','size','line','spacing')):
                            errors.append('computed typography '+selector)
                    deferred=[]
                    for k in ('title','lang','links','controls','fonts','currentImages'):
                        a,b=original[k],live[k]
                        if k=='currentImages': b=[[u.replace(host,'https://tampons.ca'),w,h] for u,w,h in b]
                        if k=='fonts':
                            # CSS local() fallback faces may be skipped if bundled WOFF2 loads first.
                            # The original hides inline desktop navigation at hydration.
                            # CSS hides it immediately offline, so its unused weight may load later.
                            a,b=[sorted(t for t in v if not t[0].endswith(' Fallback')) for v in (a,b)]
                            deferred=[t for t in a if t not in b]
                            for family,weight,style in deferred:
                                loaded=await page.evaluate("""async ([family, weight, style]) =>
                                    (await document.fonts.load(style+' '+weight+' 16px "' + family + '"','abc'))
                                      .some(f=>f.family===family && f.weight===weight && f.status==='loaded')""",[family,weight,style])
                                if not loaded: errors.append('unavailable font '+family+weight)
                            if any(t not in a for t in b):errors.append('unexpected webfont')
                            continue
                        if a!=b:errors.append('changed '+k)
                    width,height=live['document'];expected=original['document']
                    if width>context_options(view)['viewport']['width']:errors.append('horizontal overflow')
                    if live['unrevealed']!=original['unrevealed'] and live['unrevealed']:errors.append('hidden elements')
                    if any(w*h==0 for _,w,h in live['currentImages']):errors.append('image decode')
                    pixel=severe=sha=''
                    if not args.no_pixels:
                        raw=await page.screenshot(full_page=True,**SCREENSHOT)
                        sha=hashlib.sha256(raw).hexdigest()
                        pixel,severe=await asyncio.get_running_loop().run_in_executor(None,compare,raw,REF/'pages'/view/(key+'.png'))
                        if pixel!=0 and args.diffs:
                            args.diffs.mkdir(parents=True,exist_ok=True)
                            (args.diffs/(view+'-'+key+'.png')).write_bytes(raw)
                    records.append(dict(path=path,view=view,width=width,height=height,original_height=expected[1],images=len(live['currentImages']),fonts=len(live['fonts']),loaded_on_demand='|'.join(' '.join(t) for t in deferred),pixels_changed=pixel,pixels_delta_gt16=severe,local_sha256=sha,errors=' | '.join(errors)))
                    if errors:failures.append([view,path,errors])
                except Exception:
                    failures.append([view,path,traceback.format_exc()[-750:]])
                finally:await page.close()
                if len(records)%50==0:print('Checked',len(records),flush=True)
            for ctx in contexts.values():await ctx.close()
        await asyncio.gather(*(worker() for i in range(args.workers)))
        await browser.close()
    args.out.mkdir(exist_ok=True,parents=True)
    with (args.out/'viewports.csv').open('w',newline='') as f:
        if records:
            w=csv.DictWriter(f,fieldnames=records[0].keys());w.writeheader();w.writerows(sorted(records,key=lambda x:(x['path'],x['view'])))
    summary=dict(browser=version,paths=len(paths),completed=len(records),requested_paths=sorted(requests),outbound_or_writes=blocked,failures=failures,
       exact_pixels=sum(r['pixels_changed']==0 for r in records),changed_dimensions=sum(r['height']!=r['original_height'] for r in records),
       decoded_images=sum(r['images'] for r in records),pixel_comparison=not args.no_pixels)
    (args.out/'browser.json').write_text(json.dumps(summary,indent=2)+'\n')
    print({k:v for k,v in summary.items() if k not in ('requested_paths','failures')},'Failures',len(failures))
    if blocked or failures or len(records)!=len(paths)*2:print(failures[:2]);sys.exit(1)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('site',type=Path);p.add_argument('out',type=Path)
    p.add_argument('--workers',type=int,default=5);p.add_argument('--diffs',type=Path)
    p.add_argument('--no-pixels',action='store_true');p.add_argument('--sample',action='store_true')
    p.add_argument('--pages',nargs='+')
    args=p.parse_args()
    with server(args.site) as srv:
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        try:asyncio.run(run('http://127.0.0.1:'+str(srv.server_port),args))
        finally:srv.shutdown()
