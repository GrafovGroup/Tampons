"""Additional offline checks for every accordion, font, and each local browsing aid."""
import argparse,json,threading
from pathlib import Path
from playwright.sync_api import sync_playwright
from preview import server
from visual import context_options
base=Path(__file__).resolve().parents[1]
def check(site,out):
    blocked=[];errors=[]
    data={'faq_routes':{},'fonts':[],'discovery_views':[]}
    with server(site) as srv,sync_playwright() as pw:
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        local='http://127.0.0.1:%d'%srv.server_port
        browser=pw.chromium.launch(channel='chrome')
        data['browser']=browser.version
        ctx=browser.new_context(**context_options('mobile'))
        def guard(route):
            r=route.request
            if (r.url.startswith(local+'/') or r.url.startswith(base.as_uri()+'/')) and r.method=='GET':route.continue_()
            else:blocked.append(r.url);route.abort()
        ctx.route('**/*',guard)
        p=ctx.new_page()
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.on('response',lambda r:errors.append(r.url) if r.status>=400 else None)
        for f in sorted(site.rglob('index.html')):
            if 'data-acc-group' not in f.read_text(encoding='utf8'):continue
            path='/'+f.relative_to(site).as_posix()[:-11]
            path=path.rstrip('/') or '/'
            p.goto(local+path)
            count=p.evaluate("""()=>{let items=[...document.querySelectorAll('[data-acc-group] button')];
            for(let b of items){const old=b.getAttribute('aria-expanded');let panel=b.nextElementSibling;
                for(let i=0;i<2;i++){b.click();const state=b.getAttribute('aria-expanded');
                  if((state===old)!==(i===1)||panel.style.visibility!==(state==='true'?'visible':'hidden'))throw new Error('toggle mismatch')}}
            return items.length}""")
            if count:data['faq_routes'][path]=count
        assert sum(data['faq_routes'].values())==124
        for f in sorted(site.rglob('*.woff2')):
            name='/'+f.relative_to(site).as_posix()
            assert p.evaluate("""async url=>{const face=new FontFace('Inventory','url('+url+')');await face.load();return face.status}""",name)=='loaded'
            data['fonts'].append(name)
        assert len(data['fonts'])==11
        for width in (390,1440):
            p.set_viewport_size({'width':width,'height':900})
            for path in ('docs/resources.html','docs/seo/lookup.html','reference/index.html'):
                p.goto((base/path).as_uri())
                assert p.evaluate("document.documentElement.scrollWidth<=innerWidth"),path
                if path=='docs/resources.html':
                    assert p.locator('article').count()==679
                    p.locator('#kind').select_option('font')
                    assert p.locator('article').count()==11
                    p.locator('#kind').select_option('')
                    p.locator('#status').select_option('404')
                    p.locator('#query').fill('fr/service-areas')
                    assert p.locator('article').count()==1
                elif 'lookup' in path:
                    links=p.locator('a[href^="http://127.0.0.1:18192"]').count()
                    assert links>0
                else:assert p.locator('img').count()>0
                data['discovery_views'].append([width,path])
        data.update(errors=errors,blocked=blocked)
        browser.close();srv.shutdown()
    out.write_text(json.dumps(data,indent=2)+'\n')
    print(len(data['faq_routes']),'FAQ pages,',len(data['fonts']),'font files,',len(data['discovery_views']),'reference views',blocked[:3],errors[:3])
    assert not errors and not blocked
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('site',type=Path);a.add_argument('out',type=Path)
    args=a.parse_args();check(args.site,args.out)
